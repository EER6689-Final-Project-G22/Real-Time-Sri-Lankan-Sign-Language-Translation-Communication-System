"""Load the starting vocabulary from data/vocab.json.

Run once:   python -m app.seed
Add --force to overwrite concepts that already exist.

The Sinhala and Tamil words in data/vocab.json are SAMPLES. Have a fluent
signer or practitioner check every label before you rely on them.
"""

import json
import sys
from pathlib import Path

from .database import Base, SessionLocal, engine
from .models import Concept, Label
from .services import bump_version, get_concept_or_none

VOCAB_FILE = Path(__file__).resolve().parent.parent / "data" / "vocab.json"


def seed(force: bool = False) -> int:
    Base.metadata.create_all(engine)
    items = json.loads(VOCAB_FILE.read_text(encoding="utf-8"))
    changed = 0

    with SessionLocal() as db:
        version = None
        for item in items:
            existing = get_concept_or_none(db, item["id"])
            if existing is not None and not force:
                continue

            concept = existing or Concept(id=item["id"])
            if existing is None:
                db.add(concept)
            concept.category = item["category"]
            concept.hint = item.get("hint")
            concept.status = item.get("status", "approved")
            concept.labels = [
                Label(concept_id=item["id"], lang=lang, text=text)
                for lang, text in item["labels"].items()
            ]
            if version is None:
                version = bump_version(db)
            concept.updated_version = version
            changed += 1
        db.commit()

    return changed


if __name__ == "__main__":
    count = seed(force="--force" in sys.argv)
    print(f"Seeded {count} concept(s).")
