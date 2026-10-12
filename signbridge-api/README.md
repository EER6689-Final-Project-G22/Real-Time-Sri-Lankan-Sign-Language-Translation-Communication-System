# SignBridge API

FastAPI backend for the SignBridge app. Translation runs on the phone; this server
only syncs vocabulary, sign videos and the TFLite model, collects opt-in feedback,
and lets the team manage content.

## Run it (Windows PowerShell)

    python -m venv .venv
    .venv\Scripts\Activate.ps1        # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
    pip install -r requirements.txt
    copy .env.example .env            # optional; or set variables below
    $env:ADMIN_API_KEY = "choose-a-long-random-string"
    python -m app.seed                # loads data/vocab.json (sample labels, validate them!)
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

Open http://localhost:8000/docs for the interactive docs. Run tests with `pytest`.

## Endpoints

App (no login, approved content only)
- GET  /v1/manifest        -> {vocabularyVersion, modelVersion, model{url,sha256}|null, assets[]}
- GET  /v1/vocabulary?since=N -> {version, concepts[], removedIds[]}
- POST /v1/feedback        {predictedId, correctedId, confidence 0..1}

Admin (header `X-Admin-Key`)
- GET/POST /v1/admin/concepts, POST /v1/admin/concepts/{id}/status
- POST /v1/admin/concepts/{id}/asset (multipart `file`: mp4/gif/webp/png, 25 MB)
- POST /v1/admin/model (multipart `file`: .tflite, 50 MB)
- GET  /v1/admin/feedback

Files are served from /files/<name>. Always verify the sha256 in the app after download.

## Connect Flutter
- Android emulator: http://10.0.2.2:8000 ; real phone: http://<PC LAN IP>:8000 (allow port 8000 in Windows Firewall)
- `flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000`
- Add INTERNET permission to the main AndroidManifest; cleartext HTTP only in the debug manifest.

## Deploy
Use Render/Railway/Fly with a managed PostgreSQL. Set DATABASE_URL, ADMIN_API_KEY,
STORAGE_DIR (a persistent disk, or move files to object storage) and PUBLIC_BASE_URL
(your https URL). Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
Use HTTPS only in production. For schema changes later, add Alembic.

## Privacy
No accounts, no camera frames sent. Feedback stores only ids and confidence.
