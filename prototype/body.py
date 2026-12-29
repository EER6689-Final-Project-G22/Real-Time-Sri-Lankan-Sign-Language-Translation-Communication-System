"""Ath (130) + uda shareeraya (38) + muhune iriyau (52) = 220 values."""
import numpy as np
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from extract_landmarks import features

pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
    base_options=python.BaseOptions(model_asset_path="../assets/mediapipe/pose_landmarker_lite.task")))
face = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=python.BaseOptions(model_asset_path="../assets/mediapipe/face_landmarker.task"),
    output_face_blendshapes=True))

def body_values(points, w, h):
    """Urahis dekata saapekshawa shareeraye saha athe thana."""
    out = np.zeros(38, np.float32)
    if points:
        p = np.array([[q.x * w, q.y * h] for q in points[:17]])
        centre = (p[11] + p[12]) / 2
        width = max(np.linalg.norm(p[11] - p[12]), 1)
        out[:34] = ((p - centre) / width).ravel()
        out[34:] = ((p[[15, 16]] - p[0]) / width).ravel()   # nahayata dura
    return out

def full_features(image, hands, w, h):
    body = pose.detect(image).pose_landmarks
    faces = face.detect(image).face_blendshapes
    expr = np.zeros(52, np.float32)
    if faces:
        expr[:] = [c.score for c in faces[0]][:52]
    return np.concatenate([features(hands, w, h),
                           body_values(body[0] if body else None, w, h), expr])
