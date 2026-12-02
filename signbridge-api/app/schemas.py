"""Request and response shapes (what the JSON looks like).

Field names are camelCase on purpose so they match the Flutter models
(for example `vocabularyVersion`).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

LANGS = ("si", "ta", "en")
Status = Literal["draft", "approved", "retired"]


# ---------- responses the app reads ----------


class ConceptOut(BaseModel):
    id: str
    category: str
    hint: str | None
    labels: dict[str, str]
    version: int


class AssetOut(BaseModel):
    id: int
    conceptId: str
    kind: str
    url: str
    sha256: str
    bytes: int


class ModelOut(BaseModel):
    url: str
    sha256: str


class ManifestOut(BaseModel):
    vocabularyVersion: int
    modelVersion: int
    model: ModelOut | None
    assets: list[AssetOut]


class VocabularyOut(BaseModel):
    version: int
    concepts: list[ConceptOut]
    removedIds: list[str]


# ---------- what the app sends ----------


class FeedbackIn(BaseModel):
    predictedId: str = Field(min_length=1, max_length=64)
    correctedId: str | None = Field(default=None, max_length=64)
    confidence: float = Field(ge=0, le=1)


# ---------- admin ----------


class ConceptIn(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9_]{1,64}$")
    category: str = Field(min_length=1, max_length=64)
    hint: str | None = Field(default=None, max_length=200)
    labels: dict[str, str]
    status: Status = "draft"

    @field_validator("labels")
    @classmethod
    def labels_must_cover_all_languages(cls, value: dict[str, str]) -> dict[str, str]:
        missing = [lang for lang in LANGS if not value.get(lang, "").strip()]
        if missing:
            raise ValueError(f"labels needs a non-empty text for: {', '.join(missing)}")
        extra = [lang for lang in value if lang not in LANGS]
        if extra:
            raise ValueError(f"unknown language codes: {', '.join(extra)}")
        return {lang: value[lang].strip() for lang in LANGS}


class StatusIn(BaseModel):
    status: Status


class ConceptAdminOut(ConceptOut):
    status: Status


class UploadOut(BaseModel):
    filename: str
    sha256: str
    bytes: int
    vocabularyVersion: int | None = None
    modelVersion: int | None = None


class FeedbackAdminOut(BaseModel):
    id: int
    predictedId: str
    correctedId: str | None
    confidence: float
    createdAt: datetime
