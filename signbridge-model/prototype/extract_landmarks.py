"""
Phone videos -> hand landmarks CSV.

Folder structure:  videos/<SIGN_ID>/<SIGNER_ID>_<take>.mp4
Udaharana:         videos/HELP/S01_1.mp4

Setup:
    pip install mediapipe opencv-python
    MediaPipe "Hand Landmarker" docs page eken hand_landmarker.task
    download karala me script eka thiyena folder ekata danna.

Run:  python extract_landmarks.py
"""
import csv
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

VIDEO_DIR = Path("videos")
MODEL = "../assets/mediapipe/hand_landmarker.task"
OUTPUT = "landmarks.csv"
EVERY_NTH_FRAME = 5


def features(result, width, height):
    """2 hands x (wrist x,y + 21 points x,y,z) = 130 values."""
    hands = np.zeros((2, 65), dtype=np.float32)
    for landmarks, handedness in zip(result.hand_landmarks, result.handedness):
        slot = 0 if handedness[0].category_name == "Left" else 1
        # Pixel units walata harawanna (aspect ratio eka hariyata thiyaganna)
        pts = np.array([[p.x * width, p.y * height, p.z * width] for p in landmarks])
        wrist = pts[0].copy()
        pts -= wrist
        scale = np.linalg.norm(pts, axis=1).max()
        if scale > 0:
            pts /= scale
        hands[slot] = np.concatenate(
            [[wrist[0] / width, wrist[1] / height], pts.flatten()]
        )
    return hands.flatten()


def main():
    options = vision.HandLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=MODEL),
        running_mode=vision.RunningMode.IMAGE,
        num_hands=2,
    )
    videos = sorted(VIDEO_DIR.glob("*/*.mp4"))
    if not videos:
        raise SystemExit("videos/<SIGN_ID>/<SIGNER_ID>_<take>.mp4 hamba une naha")

    with vision.HandLandmarker.create_from_options(options) as detector, \
            open(OUTPUT, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["label", "signer", "video"] + [f"f{i}" for i in range(130)])

        for path in videos:
            cap = cv2.VideoCapture(str(path))
            frame_no = saved = 0
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                if frame_no % EVERY_NTH_FRAME == 0:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                    result = detector.detect(image)
                    if result.hand_landmarks:
                        h, w = frame.shape[:2]
                        signer = path.stem.split("_")[0]
                        writer.writerow(
                            [path.parent.name, signer, path.name]
                            + features(result, w, h).tolist()
                        )
                        saved += 1
                frame_no += 1
            cap.release()
            print(f"{path}: {saved} frames")


if __name__ == "__main__":
    main()
