"""Admin endpoints for the team: manage vocabulary, upload sign files and models.

Every route here needs the `X-Admin-Key` header. The mobile app never calls
these routes, so the key is never inside the app.
"""

import hashlib
import secrets

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config import get_settings
from ..database import get_db
from ..models import Asset, Concept, Feedback, Label, Release
from ..schemas import (
    ConceptAdminOut,
    ConceptIn,
    FeedbackAdminOut,
    StatusIn,
    UploadOut,
)
from ..services import bump_version, concept_admin_out, get_concept_or_none

MAX_ASSET_BYTES = 25 * 1024 * 1024
MAX_MODEL_BYTES = 50 * 1024 * 1024
ASSET_EXTENSIONS = {".mp4": "video", ".gif": "gif", ".webp": "image", ".png": "image"}


def require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    configured = get_settings().admin_api_key
    if not configured:
        raise HTTPException(503, "Admin API is disabled. Set the ADMIN_API_KEY environment variable.")
    if not x_admin_key or not secrets.compare_digest(
        x_admin_key.encode("utf-8"), configured.encode("utf-8")
    ):
        raise HTTPException(401, "Invalid admin key.")


router = APIRouter(prefix="/v1/admin", tags=["admin"], dependencies=[Depends(require_admin)])


async def _read_limited(upload: UploadFile, max_bytes: int) -> bytes:
    data = bytearray()
    while chunk := await upload.read(1024 * 1024):
        data.extend(chunk)
        if len(data) > max_bytes:
            raise HTTPException(413, f"File is larger than {max_bytes // (1024 * 1024)} MB.")
    if not data:
        raise HTTPException(400, "The uploaded file is empty.")
    return bytes(data)


def _extension(upload: UploadFile) -> str:
    name = (upload.filename or "").lower()
    dot = name.rfind(".")
    return name[dot:] if dot != -1 else ""


# ---------- concepts ----------


@router.get("/concepts", response_model=list[ConceptAdminOut])
def list_concepts(db: Session = Depends(get_db)):
    """Every concept, including drafts and retired ones."""
    rows = db.scalars(
        select(Concept).options(selectinload(Concept.labels)).order_by(Concept.id)
    ).all()
    return [concept_admin_out(c) for c in rows]


@router.post("/concepts", response_model=ConceptAdminOut)
def upsert_concept(body: ConceptIn, db: Session = Depends(get_db)):
    """Create a concept, or update it if the id already exists."""
    concept = get_concept_or_none(db, body.id)
    if concept is None:
        concept = Concept(id=body.id)
        db.add(concept)

    concept.category = body.category
    concept.hint = body.hint
    concept.status = body.status
    concept.labels = [Label(concept_id=body.id, lang=lang, text=text) for lang, text in body.labels.items()]
    concept.updated_version = bump_version(db)

    db.commit()
    return concept_admin_out(concept)


@router.post("/concepts/{concept_id}/status", response_model=ConceptAdminOut)
def set_status(concept_id: str, body: StatusIn, db: Session = Depends(get_db)):
    """Approve a concept after a practitioner has validated it, or retire it."""
    concept = get_concept_or_none(db, concept_id)
    if concept is None:
        raise HTTPException(404, "Unknown concept.")
    concept.status = body.status
    concept.updated_version = bump_version(db)
    db.commit()
    return concept_admin_out(concept)


@router.post("/concepts/{concept_id}/asset", response_model=UploadOut)
async def upload_asset(
    concept_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Attach a sign video or GIF to a concept."""
    concept = get_concept_or_none(db, concept_id)
    if concept is None:
        raise HTTPException(404, "Unknown concept.")

    ext = _extension(file)
    if ext not in ASSET_EXTENSIONS:
        raise HTTPException(400, f"Allowed file types: {', '.join(sorted(ASSET_EXTENSIONS))}")

    data = await _read_limited(file, MAX_ASSET_BYTES)
    digest = hashlib.sha256(data).hexdigest()
    # The name comes from the validated concept id and the hash, never from the
    # uploaded file name, so nothing the client sends can choose the path.
    filename = f"{concept.id}_{digest[:12]}{ext}"

    storage = get_settings().storage_dir
    storage.mkdir(parents=True, exist_ok=True)
    (storage / filename).write_bytes(data)

    db.add(
        Asset(
            concept_id=concept.id,
            kind=ASSET_EXTENSIONS[ext],
            filename=filename,
            sha256=digest,
            bytes=len(data),
        )
    )
    version = bump_version(db)
    concept.updated_version = version
    db.commit()

    return UploadOut(filename=filename, sha256=digest, bytes=len(data), vocabularyVersion=version)


# ---------- model releases ----------


@router.post("/model", response_model=UploadOut)
async def upload_model(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Publish a new .tflite model. The app downloads it on its next update check."""
    if _extension(file) != ".tflite":
        raise HTTPException(400, "Upload a .tflite file.")

    data = await _read_limited(file, MAX_MODEL_BYTES)
    digest = hashlib.sha256(data).hexdigest()
    filename = f"model_{digest[:12]}.tflite"

    storage = get_settings().storage_dir
    storage.mkdir(parents=True, exist_ok=True)
    (storage / filename).write_bytes(data)

    release = Release(model_filename=filename, model_sha256=digest)
    db.add(release)
    db.commit()

    return UploadOut(filename=filename, sha256=digest, bytes=len(data), modelVersion=release.version)


# ---------- feedback ----------


@router.get("/feedback", response_model=list[FeedbackAdminOut])
def list_feedback(limit: int = 100, db: Session = Depends(get_db)):
    """Most recent correction reports, for the AI team."""
    limit = max(1, min(limit, 500))
    rows = db.scalars(select(Feedback).order_by(Feedback.id.desc()).limit(limit)).all()
    return [
        FeedbackAdminOut(
            id=r.id,
            predictedId=r.predicted_id,
            correctedId=r.corrected_id,
            confidence=r.confidence,
            createdAt=r.created_at,
        )
        for r in rows
    ]
