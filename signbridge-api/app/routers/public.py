"""Endpoints the mobile app calls. No login: they only return approved content."""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Asset, Concept, Feedback, Release
from ..schemas import (
    AssetOut,
    FeedbackIn,
    ManifestOut,
    ModelOut,
    VocabularyOut,
)
from ..services import concept_out, current_version, files_base_url

router = APIRouter(prefix="/v1", tags=["app"])


@router.get("/manifest", response_model=ManifestOut)
def manifest(request: Request, db: Session = Depends(get_db)):
    """The cheap 'is there anything new?' check the app calls first."""
    base = files_base_url(request)

    assets = db.scalars(
        select(Asset)
        .join(Concept, Concept.id == Asset.concept_id)
        .where(Concept.status == "approved")
        .order_by(Asset.id)
    ).all()

    release = db.scalars(select(Release).order_by(Release.version.desc())).first()

    return ManifestOut(
        vocabularyVersion=current_version(db),
        modelVersion=release.version if release else 0,
        model=(
            ModelOut(url=f"{base}/{release.model_filename}", sha256=release.model_sha256)
            if release
            else None
        ),
        assets=[
            AssetOut(
                id=a.id,
                conceptId=a.concept_id,
                kind=a.kind,
                url=f"{base}/{a.filename}",
                sha256=a.sha256,
                bytes=a.bytes,
            )
            for a in assets
        ],
    )


@router.get("/vocabulary", response_model=VocabularyOut)
def vocabulary(since: int = Query(0, ge=0), db: Session = Depends(get_db)):
    """Concepts changed after version `since`. Use since=0 for everything."""
    changed = db.scalars(
        select(Concept)
        .where(Concept.updated_version > since, Concept.status == "approved")
        .options(selectinload(Concept.labels))
        .order_by(Concept.id)
    ).all()

    # Concepts that were approved before and are not any more: the app deletes them.
    removed = db.scalars(
        select(Concept.id)
        .where(Concept.updated_version > since, Concept.status != "approved")
        .order_by(Concept.id)
    ).all()

    return VocabularyOut(
        version=current_version(db),
        concepts=[concept_out(c) for c in changed],
        removedIds=list(removed),
    )


@router.post("/feedback", status_code=201)
def feedback(body: FeedbackIn, db: Session = Depends(get_db)):
    """Opt-in correction reports. Stores only the fields below."""
    db.add(
        Feedback(
            predicted_id=body.predictedId,
            corrected_id=body.correctedId,
            confidence=body.confidence,
        )
    )
    db.commit()
    return {"ok": True}
