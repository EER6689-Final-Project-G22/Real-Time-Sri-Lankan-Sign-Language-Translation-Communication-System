"""SLSL two-way communication web application.

Start:  python -m uvicorn main:app --host 0.0.0.0 --port 8000
Open:   http://localhost:8000/app

The older prototype servers (app.py / app_all.py with /teach) are unchanged and
can still be started on their own:  python -m uvicorn app_all:app --port 8001
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from slsl.api import router, services
from slsl.config import ROOT, settings


@asynccontextmanager
async def lifespan(_app):
    services.start()  # loads MediaPipe, the trained model and LaBSE in the background
    yield


app = FastAPI(title="SLSL Two-Way Communication", version="1.0", lifespan=lifespan)
app.include_router(router)

settings.sign_video_dir.mkdir(parents=True, exist_ok=True)
app.mount("/videos", StaticFiles(directory=settings.sign_video_dir), name="videos")
app.mount("/static", StaticFiles(directory=ROOT / "web"), name="static")


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/app")


@app.get("/app", include_in_schema=False)
def web_app():
    return FileResponse(ROOT / "web" / "index.html", headers={"Cache-Control": "no-cache"})
