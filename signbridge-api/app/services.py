"""Small helpers shared by the routers."""

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .models import Concept, Meta
from .schemas import ConceptAdminOut, ConceptOut

VERSION_KEY = "vocabulary_version"


def current_version(db: Session) -> int:
    row = db.get(Meta, VERSION_KEY)
    return row.value if row else 0


def bump_version(db: Session) -> int:
    """Increase the global vocabulary version by one and return the new value.

    Call this whenever approved content changes, then stamp the changed
    concept's `updated_version` with the returned number.
    """
    row = db.get(Meta, VERSION_KEY)
    if row is None:
        row = Meta(key=VERSION_KEY, value=0)
        db.add(row)
    row.value += 1
    db.flush()
    return row.value


def files_base_url(request: Request) -> str:
    settings = get_settings()
    base = settings.public_base_url or str(request.base_url).rstrip("/")
    return f"{base}/files"


def concept_out(concept: Concept) -> ConceptOut:
    return ConceptOut(
        id=concept.id,
        category=concept.category,
        hint=concept.hint,
        labels={label.lang: label.text for label in concept.labels},
        version=concept.updated_version,
    )


def concept_admin_out(concept: Concept) -> ConceptAdminOut:
    base = concept_out(concept)
    return ConceptAdminOut(**base.model_dump(), status=concept.status)  # type: ignore[arg-type]


def get_concept_or_none(db: Session, concept_id: str) -> Concept | None:
    return db.scalars(select(Concept).where(Concept.id == concept_id)).first()
