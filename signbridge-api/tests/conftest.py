import os
import tempfile
from pathlib import Path

# These must be set BEFORE the app is imported, because the database engine
# and storage folder are created at import time.
_tmp = Path(tempfile.mkdtemp(prefix="signbridge_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp / 'test.db'}"
os.environ["STORAGE_DIR"] = str(_tmp / "storage")
os.environ["ADMIN_API_KEY"] = "test-key"
os.environ.pop("PUBLIC_BASE_URL", None)

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

ADMIN = {"X-Admin-Key": "test-key"}


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


def concept_body(cid="water", status="draft"):
    return {
        "id": cid,
        "category": "Daily life",
        "hint": "A daily need",
        "status": status,
        "labels": {"en": "Water", "si": "වතුර", "ta": "தண்ணீர்"},
    }
