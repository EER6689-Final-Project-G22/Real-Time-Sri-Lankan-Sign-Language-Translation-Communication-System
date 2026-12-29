import json, os, tempfile
import cv2, joblib
import mediapipe as mp
from fastapi import FastAPI, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from rag import suggest
from extract_landmarks import features, MODEL, EVERY_NTH_FRAME

THRESHOLD = 0.7
app = FastAPI()
os.makedirs("../data/sign_videos", exist_ok=True)
app.mount("/videos", StaticFiles(directory="../data/sign_videos"), name="videos")
model = joblib.load("model.joblib")
with open("../slsl/rag/knowledge_base/concepts.json", encoding="utf-8") as f:
    concepts = json.load(f)
detector = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
    base_options=python.BaseOptions(model_asset_path=MODEL), num_hands=2))

@app.post("/recognise")
def recognise(file: UploadFile):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
        tmp.write(file.file.read())
    cap, rows, n = cv2.VideoCapture(tmp.name), [], 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if n % EVERY_NTH_FRAME == 0:
            image = mp.Image(image_format=mp.ImageFormat.SRGB,
                             data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            result = detector.detect(image)
            if result.hand_landmarks:
                h, w = frame.shape[:2]
                rows.append(features(result, w, h))
        n += 1
    cap.release()
    os.remove(tmp.name)
    if not rows:
        return {"text": None}
    probs = model.predict_proba(rows).mean(axis=0)
    i = probs.argmax()
    concept = concepts.get(model.classes_[i])
    if probs[i] < THRESHOLD or not concept:
        return {"text": None}
    return {"text": concept["si"]}

def clean(s):
    return " ".join(s.replace("?", "").replace(".", "").split())

@app.get("/reply")
def reply(text: str):
    for c in concepts.values():
        if clean(c["si"]) == clean(text) and os.path.exists("../data/sign_videos/" + c["video"]):
            return {"video": "/videos/" + c["video"]}
    return {"video": None}

@app.get("/suggest")
def suggestions(text: str):
    return suggest(text)

@app.get("/concepts")
def list_concepts():
    return [c["si"] for c in concepts.values()]

@app.get("/", response_class=HTMLResponse)
def home():
    with open("index.html", encoding="utf-8") as f:
        return f.read()


# ---- Live camera ----
import threading
import numpy as np
lock = threading.Lock()

@app.post("/frame")
def one_frame(file: UploadFile):
    data = np.frombuffer(file.file.read(), np.uint8)
    frame = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if frame is None:
        return {"text": None}
    image = mp.Image(image_format=mp.ImageFormat.SRGB,
                     data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    with lock:
        result = detector.detect(image)
    if not result.hand_landmarks:
        return {"text": None, "hand": False}
    h, w = frame.shape[:2]
    probs = model.predict_proba([features(result, w, h)])[0]
    i = probs.argmax()
    concept = concepts.get(model.classes_[i])
    ok = probs[i] >= THRESHOLD and concept
    return {"text": concept["si"] if ok else None, "hand": True}

@app.get("/live", response_class=HTMLResponse)
def live():
    with open("live.html", encoding="utf-8") as f:
        return f.read()
