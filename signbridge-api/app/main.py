"""SignBridge API entry point.

Run with:  uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401  (registers the tables)
from .config import get_settings
from .database import Base, engine
from .routers import admin, public

settings = get_settings()
settings.storage_dir.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Creates the tables on first start. For schema changes later, use Alembic.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="SignBridge API",
    version="0.1.0",
    description="Content sync and feedback for the SignBridge mobile app.",
    lifespan=lifespan,
)

app.include_router(public.router)
app.include_router(admin.router)

# Sign videos and model files, downloaded by the app using URLs from /v1/manifest.
app.mount("/files", StaticFiles(directory=settings.storage_dir), name="files")


@app.get("/health", tags=["app"])
def health():
    return {"status": "ok"}
