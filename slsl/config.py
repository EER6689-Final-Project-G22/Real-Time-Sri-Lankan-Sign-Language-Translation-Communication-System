"""Central configuration for the SLSL communication system.

Every setting can be changed in ONE place: the `.env` file in the project root
(copy `.env.example`), or a real environment variable with the same name.
Real environment variables win over `.env`.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Tiny .env reader (KEY=VALUE lines) so no extra package is needed."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(ROOT / ".env")


def _path(name: str, default: str) -> Path:
    p = Path(os.getenv(name, default))
    return p if p.is_absolute() else ROOT / p


def _float(name: str, default: float) -> float:
    return float(os.getenv(name, default))


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


@dataclass(frozen=True)
class Settings:
    # ---- Dataset -----------------------------------------------------------
    # Folder that contains the SSL400 videos (Category/Sign/<file>.mp4).
    dataset_path: Path = field(default_factory=lambda: _path("DATASET_PATH", "Dataset - Original"))
    # The 20+ sign classes used for this phase.
    selected_signs_file: Path = field(default_factory=lambda: _path("SELECTED_SIGNS_FILE", "data/selected_signs.json"))
    # Take every Nth video frame. SSL400 clips are 10 fps x 32 frames, so 1 = 10 fps,
    # the same rate the browser sends frames during live recognition.
    frame_step: int = field(default_factory=lambda: _int("FRAME_STEP", 1))

    # ---- Stored outputs ----------------------------------------------------
    processed_dir: Path = field(default_factory=lambda: _path("PROCESSED_DIR", "data/processed"))
    model_dir: Path = field(default_factory=lambda: _path("MODEL_DIR", "artifacts/models"))
    report_dir: Path = field(default_factory=lambda: _path("REPORT_DIR", "artifacts/reports"))
    cache_dir: Path = field(default_factory=lambda: _path("CACHE_DIR", "artifacts/cache"))
    sign_video_dir: Path = field(default_factory=lambda: _path("SIGN_VIDEO_DIR", "data/sign_videos"))

    # ---- Knowledge base (approved Sinhala phrases <-> SLSL concepts) -------
    knowledge_base: Path = field(default_factory=lambda: _path("KNOWLEDGE_BASE", "slsl/rag/knowledge_base/concepts.json"))
    rag_eval_file: Path = field(default_factory=lambda: _path("RAG_EVAL_FILE", "slsl/rag/knowledge_base/rag_eval.json"))

    # ---- MediaPipe model files ---------------------------------------------
    hand_model: Path = field(default_factory=lambda: _path("HAND_MODEL", "assets/mediapipe/hand_landmarker.task"))
    pose_model: Path = field(default_factory=lambda: _path("POSE_MODEL", "assets/mediapipe/pose_landmarker_lite.task"))
    face_model: Path = field(default_factory=lambda: _path("FACE_MODEL", "assets/mediapipe/face_landmarker.task"))

    # ---- Recognition -------------------------------------------------------
    # Empty = use the threshold that train_selected.py calibrated and saved.
    recognition_threshold: float | None = field(
        default_factory=lambda: float(os.environ["RECOGNITION_THRESHOLD"])
        if os.getenv("RECOGNITION_THRESHOLD") else None)
    min_sign_frames: int = field(default_factory=lambda: _int("MIN_SIGN_FRAMES", 4))

    # ---- RAG ---------------------------------------------------------------
    embedding_model: str = field(default_factory=lambda: os.getenv("EMBEDDING_MODEL", "sentence-transformers/LaBSE"))
    rag_top_k: int = field(default_factory=lambda: _int("RAG_TOP_K", 3))
    # score >= match threshold  -> confident match (video plays)
    # score >= uncertain        -> show candidates, officer must confirm
    # below                      -> no match
    rag_match_threshold: float = field(default_factory=lambda: _float("RAG_MATCH_THRESHOLD", 0.68))
    rag_uncertain_threshold: float = field(default_factory=lambda: _float("RAG_UNCERTAIN_THRESHOLD", 0.52))
    # auto = use Claude re-ranking only if ANTHROPIC_API_KEY is set; off = never.
    rag_use_llm: str = field(default_factory=lambda: os.getenv("RAG_USE_LLM", "auto").lower())
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "claude-haiku-5-5"))

    @property
    def llm_enabled(self) -> bool:
        return self.rag_use_llm != "off" and bool(os.getenv("ANTHROPIC_API_KEY"))


settings = Settings()
