"""SLSL -> Sinhala: turn the frames of one sign into an approved Sinhala phrase.

    webcam frame -> FrameFeatureExtractor (MediaPipe) -> per-frame features
    frames of one sign -> trained model -> class probabilities
    -> top-5 + confidence -> threshold check -> Sinhala text (or "uncertain")

The model file (artifacts/models/slsl_recognizer.joblib) is a dict written by
train_selected.py. It carries everything inference needs: the model, the
feature set it was trained on and the calibrated confidence threshold.
"""
from __future__ import annotations

import joblib
import numpy as np

from ..config import settings

MODEL_FILE = "slsl_recognizer.joblib"


class RecognitionService:
    def __init__(self, knowledge_base: dict):
        self.kb = knowledge_base
        path = settings.model_dir / MODEL_FILE
        if not path.exists():
            raise FileNotFoundError(
                f"No trained model at {path}. Run: python -m scripts.train_selected")
        bundle = joblib.load(path)
        self.model = bundle["model"]
        self.feature_set = bundle["feature_set"]
        self.info = bundle["info"]
        self.threshold = (settings.recognition_threshold
                          if settings.recognition_threshold is not None else bundle["threshold"])

    def _label(self, cid: str) -> dict:
        c = self.kb.get(cid, {})
        return {"id": cid, "si": c.get("si", cid), "en": c.get("en", cid)}

    def predict(self, frames: list[list[float]]) -> dict:
        frames = [f for f in frames if f is not None]
        if len(frames) < settings.min_sign_frames:
            return {"status": "too_short", "best": None, "top5": [], "threshold": self.threshold,
                    "message": f"Only {len(frames)} frame(s) with hands. Sign again a little slower."}
        seq = np.asarray(frames, dtype=np.float32)
        probs = self.model.predict_proba([seq])[0]
        order = np.argsort(probs)[::-1][:5]
        top5 = [{**self._label(str(self.model.classes_[i])), "confidence": round(float(probs[i]), 4)}
                for i in order]
        best = top5[0]
        if best["confidence"] >= self.threshold:
            return {"status": "recognised", "best": best, "top5": top5, "threshold": self.threshold,
                    "message": "Sign recognised."}
        # Low confidence: do NOT pretend. Show the options so a person can pick.
        return {"status": "uncertain", "best": None, "top5": top5, "threshold": self.threshold,
                "message": "Not sure which sign this is. Please repeat it or pick from the list."}
