"""Approved vocabulary (knowledge base) = concepts.json.

Format (one entry per SLSL concept; the key is the SSL400 sign folder name):
    "Help": {"si": "උදව්",                 approved Sinhala phrase shown to users
             "video": "Help.mp4",          sign video in data/sign_videos/
             "examples": ["උදව් කරන්න"],   other ways to say it (used by RAG retrieval)
             "en": "Help", "category": "Verbs"}
The older prototype files (app.py, teach.html ...) read the same file.
"""
from __future__ import annotations

import json
from functools import lru_cache

from ..config import settings


@lru_cache(maxsize=1)
def load_knowledge_base() -> dict:
    with open(settings.knowledge_base, encoding="utf-8") as f:
        kb = json.load(f)
    for cid, c in kb.items():
        if not c.get("si") or not c.get("video"):
            raise ValueError(f"concepts.json entry '{cid}' needs 'si' and 'video'")
        c.setdefault("examples", [])
        c.setdefault("en", cid)
    return kb
