"""HTTP API (all routes under /api). Business logic lives in the services;
this module only validates input, calls a service and shapes the JSON."""
from __future__ import annotations

import json
import threading
import traceback
from dataclasses import asdict

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from .config import settings
from .rag.knowledge import load_knowledge_base
from .rag.videos import video_url

router = APIRouter(prefix="/api")


# ------------------------------------------------------------------ services
class Services:
    """Loads the heavy parts (MediaPipe, trained model, LaBSE) once, in a
    background thread, so the web server starts instantly. /api/health shows
    the loading state and any error."""

    def __init__(self):
        self.kb = load_knowledge_base()
        self.recognition = self.extractor = self.rag = None
        self.errors: dict[str, str] = {}
        self.loading = {"recognition": True, "rag": True}

    def start(self):
        threading.Thread(target=self._load_recognition, daemon=True).start()
        threading.Thread(target=self._load_rag, daemon=True).start()

    def _load_recognition(self):
        try:
            from .recognition.features import FrameFeatureExtractor
            from .recognition.service import RecognitionService
            self.recognition = RecognitionService(self.kb)
            self.extractor = FrameFeatureExtractor(self.recognition.feature_set)
        except Exception as e:
            self.errors["recognition"] = str(e)
            traceback.print_exc()
        self.loading["recognition"] = False

    def _load_rag(self):
        try:
            from .rag.service import RagService
            self.rag = RagService(self.kb, lambda cid: video_url(self.kb.get(cid)))
        except Exception as e:
            self.errors["rag"] = str(e)
            traceback.print_exc()
        self.loading["rag"] = False

    def need(self, name: str):
        svc = getattr(self, name)
        if svc is None:
            if self.loading[name]:
                raise HTTPException(503, f"The {name} service is still loading. Try again in a few seconds.")
            raise HTTPException(503, f"The {name} service is not available: {self.errors.get(name)}")
        return svc


services = Services()


def _report(name: str):
    path = settings.report_dir / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


# ------------------------------------------------------------------ system
@router.get("/health")
def health():
    kb = services.kb
    return {
        "status": "ok",
        "recognition": {"ready": services.recognition is not None,
                        "loading": services.loading["recognition"],
                        "error": services.errors.get("recognition")},
        "rag": {"ready": services.rag is not None, "loading": services.loading["rag"],
                "error": services.errors.get("rag"), "embedding_model": settings.embedding_model,
                "llm_rerank": settings.llm_enabled},
        "dataset_available": settings.dataset_path.is_dir(),
        "vocabulary": {"concepts": len(kb),
                       "with_video": sum(video_url(c) is not None for c in kb.values())},
    }


@router.get("/dataset")
def dataset_info():
    selected = (json.loads(settings.selected_signs_file.read_text(encoding="utf-8"))
                if settings.selected_signs_file.exists() else None)
    return {"dataset_path": str(settings.dataset_path),
            "dataset_available": settings.dataset_path.is_dir(),
            "selection": selected,
            "processed": _report("dataset_summary.json")}


@router.get("/model")
def model_info():
    rec = services.need("recognition")
    return {**rec.info, "threshold": rec.threshold, "feature_set": rec.feature_set}


@router.get("/evaluation")
def evaluation():
    rag = _report("rag_evaluation.json")
    if rag:  # keep the summary, drop per-sentence rows
        rag = {k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in rag.items()}
    return {"recognition": _report("recognition_evaluation.json"), "rag": rag}


# ------------------------------------------------------------------ vocabulary
@router.get("/vocabulary")
def vocabulary():
    return [{"id": cid, "si": c["si"], "en": c["en"], "category": c.get("category"),
             "examples": c["examples"], "video": video_url(c)}
            for cid, c in services.kb.items()]


@router.get("/vocabulary/{concept_id}/video")
def concept_video(concept_id: str):
    c = services.kb.get(concept_id)
    if c is None:
        raise HTTPException(404, "Unknown concept.")
    url = video_url(c)
    if url is None:
        raise HTTPException(404, "This concept has no sign video yet. Run python -m scripts.prepare_dataset.")
    return {"id": concept_id, "si": c["si"], "video": url}


# ------------------------------------------------------------------ SLSL -> Sinhala
@router.post("/recognition/landmarks")
async def landmarks(file: UploadFile = File(...)):
    """One webcam JPEG -> feature vector of that frame (null if no hand)."""
    services.need("recognition")
    data = await file.read()
    if not data:
        raise HTTPException(400, "Empty image.")
    try:
        f = services.extractor.from_jpeg(data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"hand": f is not None, "features": None if f is None else f.round(5).tolist()}


class FramesIn(BaseModel):
    frames: list[list[float]] = Field(..., description="per-frame features from /recognition/landmarks")


@router.post("/recognition/predict")
def predict(body: FramesIn):
    rec = services.need("recognition")
    dims = {len(f) for f in body.frames}
    if dims and dims != {services.extractor.dim}:
        raise HTTPException(400, f"Each frame must have {services.extractor.dim} values.")
    return rec.predict(body.frames)


# ------------------------------------------------------------------ Sinhala -> SLSL
class TextIn(BaseModel):
    text: str = Field(..., max_length=500)


@router.post("/rag/query")
def rag_query(body: TextIn):
    r = services.need("rag").query(body.text)
    out = asdict(r)
    out["thresholds"] = {"match": settings.rag_match_threshold,
                         "uncertain": settings.rag_uncertain_threshold}
    return out


@router.get("/rag/examples")
def rag_examples():
    cases = (json.loads(settings.rag_eval_file.read_text(encoding="utf-8"))
             if settings.rag_eval_file.exists() else [])
    picks = [c["text"] for c in cases if c["kind"] in ("question", "request", "polite request")][:8]
    picks += [c["text"] for c in cases if c["kind"] in ("negation", "number")][:3]
    return picks
