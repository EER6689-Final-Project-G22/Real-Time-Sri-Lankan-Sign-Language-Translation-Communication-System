import cv2, joblib
import mediapipe as mp
import numpy as np
from fastapi import UploadFile
from fastapi.responses import HTMLResponse
from app import app, detector, lock, concepts
from extract_landmarks import features
from train_utils import to_vector
from body import full_features

model = joblib.load("model_all.joblib")

@app.post("/points")
def points(file: UploadFile):
    frame = cv2.imdecode(np.frombuffer(file.file.read(), np.uint8), cv2.IMREAD_COLOR)
    image = mp.Image(image_format=mp.ImageFormat.SRGB,
                     data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    with lock:
        result = detector.detect(image)
        if not result.hand_landmarks:
            return {"f": None}
        h, w = frame.shape[:2]
        return {"f": full_features(image, result, w, h).tolist()}

@app.post("/classify")
def classify(frames: list[list[float]]):
    probs = model.predict_proba([to_vector(frames)])[0]
    if probs.max() < 0.25:
        return []
    out = []
    for i in probs.argsort()[::-1][:5]:
        name = str(model.classes_[i])
        out.append(concepts.get(name, {}).get("si", name))
    return out

@app.get("/all", response_class=HTMLResponse)
def page():
    with open("live_all.html", encoding="utf-8") as f:
        top = f.read()
    with open("live.html", encoding="utf-8") as f:
        return top + "<hr>" + f.read().split("<hr>", 1)[1]

@app.get("/app", response_class=HTMLResponse)
def ui():
    with open("ui.html", encoding="utf-8") as f:
        return f.read()

@app.get("/signs")
def signs():
    return {k: v["si"] for k, v in concepts.items()}

@app.post("/sample")
def sample(label: str, frames: list[list[float]]):
    import json
    with lock:
        with open("my_samples_full.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"label": label, "frames": frames}) + "\n")
        with open("my_samples_full.jsonl", encoding="utf-8") as f:
            count = sum(json.loads(x)["label"] == label for x in f)
    return {"count": count}

@app.get("/list")
def concept_list():
    return concepts

@app.get("/counts")
def counts():
    import json, os
    out = {}
    if os.path.exists("my_samples_full.jsonl"):
        with open("my_samples_full.jsonl", encoding="utf-8") as f:
            for line in f:
                label = json.loads(line)["label"]
                out[label] = out.get(label, 0) + 1
    return out

@app.post("/train")
def train():
    global model
    import os, subprocess, sys
    r = subprocess.run([sys.executable, "train_office.py", "Dataset - Original"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if r.returncode:
        return {"log": r.stderr[-2000:]}
    model = joblib.load("model_all.joblib")
    return {"log": r.stdout}

@app.get("/teach", response_class=HTMLResponse)
def teach():
    with open("teach.html", encoding="utf-8") as f:
        return f.read()
