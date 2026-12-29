"""Dataset - Original (photos + videos) -> landmarks.csv
Run:  python extract_dataset.py "C:\\path\\Dataset - Original"
Folder structure:  <root>/<SIGN>/.../file"""
import csv, re, sys
from pathlib import Path
import cv2, numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from extract_landmarks import features, MODEL, EVERY_NTH_FRAME

IMAGES = {".jpg", ".jpeg", ".png", ".bmp"}
VIDEOS = {".mp4", ".mov", ".avi", ".mkv"}

def frames(path):
    if path.suffix.lower() in IMAGES:
        img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
        if img is not None:
            yield img
        return
    cap, n = cv2.VideoCapture(str(path)), 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if n % EVERY_NTH_FRAME == 0:
            yield frame
        n += 1
    cap.release()

root = Path(sys.argv[1])
files = [p for p in sorted(root.rglob("*"))
         if p.suffix.lower() in IMAGES | VIDEOS and len(p.relative_to(root).parts) > 1]
if not files:
    raise SystemExit("Files hamba une naha. Path eka balanna.")

detector = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
    base_options=python.BaseOptions(model_asset_path=MODEL), num_hands=2))
counts = {}
with open("landmarks.csv", "w", newline="", encoding="utf-8") as f:
    out = csv.writer(f)
    out.writerow(["label", "signer", "video"] + [f"f{i}" for i in range(130)])
    for i, path in enumerate(files, 1):
        rel = path.relative_to(root)
        label = rel.parts[0]
        m = re.match(r"(S\d+)_", path.name)
        signer = m.group(1) if m else "UNK"
        for frame in frames(path):
            result = detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB,
                                     data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
            if result.hand_landmarks:
                h, w = frame.shape[:2]
                out.writerow([label, signer, rel.as_posix()]
                             + features(result, w, h).tolist())
                counts[label] = counts.get(label, 0) + 1
        if i % 50 == 0:
            print(f"{i}/{len(files)} files")

for label, n in sorted(counts.items()):
    print(label, n)
