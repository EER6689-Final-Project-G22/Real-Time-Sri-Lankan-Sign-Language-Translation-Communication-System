"""Feature extraction: one camera frame -> one numeric feature vector.

The SAME code is used for training (dataset videos) and for live recognition
(browser webcam frames). Using identical features in both places is the most
important rule for a recognition model that works outside the lab.

Per-frame layout (220 values):
    [0:130]   hands  - 2 hands x (wrist x,y + 21 points x,y,z), each hand made
                       relative to its wrist and scaled to hand size, so the
                       position and size of the person in the image do not matter.
                       (reused from extract_landmarks.features)
    [130:168] body   - 17 upper-body pose points relative to the shoulders,
                       plus both wrists relative to the nose (38 values).
    [168:220] face   - 52 MediaPipe face blendshape scores (facial expression,
                       e.g. raised eyebrows used for questions in SLSL).

A trained model stores which part it uses ("hands" = first 130 values,
"holistic" = all 220), and live recognition uses the same part.
"""
from __future__ import annotations

import threading

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from prototype.extract_landmarks import features as hand_features  # existing, unchanged
from prototype.train_utils import to_vector  # existing: sequence -> fixed-length vector

from ..config import settings

HAND_DIM, BODY_DIM, FACE_DIM = 130, 38, 52
FEATURE_SETS = {"hands": HAND_DIM, "holistic": HAND_DIM + BODY_DIM + FACE_DIM}

__all__ = ["FrameFeatureExtractor", "to_vector", "sequence_to_vector", "FEATURE_SETS"]


def _base(model_path) -> mp_python.BaseOptions:
    # Load the model as bytes: MediaPipe's C++ loader cannot always open
    # Windows paths that contain non-ASCII characters.
    if not model_path.exists():
        raise FileNotFoundError(f"MediaPipe model file missing: {model_path}")
    with open(model_path, "rb") as f:
        return mp_python.BaseOptions(model_asset_buffer=f.read())


def body_values(points, width, height) -> np.ndarray:
    """Upper-body pose relative to the shoulders (same maths as body.py)."""
    out = np.zeros(BODY_DIM, np.float32)
    if points:
        p = np.array([[q.x * width, q.y * height] for q in points[:17]])
        centre = (p[11] + p[12]) / 2
        shoulder_width = max(np.linalg.norm(p[11] - p[12]), 1)
        out[:34] = ((p - centre) / shoulder_width).ravel()
        out[34:] = ((p[[15, 16]] - p[0]) / shoulder_width).ravel()  # wrists vs nose
    return out


class FrameFeatureExtractor:
    """Wraps the MediaPipe landmarkers. Thread-safe (one lock per extractor)."""

    def __init__(self, feature_set: str = "holistic"):
        if feature_set not in FEATURE_SETS:
            raise ValueError(f"feature_set must be one of {list(FEATURE_SETS)}")
        self.feature_set = feature_set
        self.dim = FEATURE_SETS[feature_set]
        self._lock = threading.Lock()

        self.hands = vision.HandLandmarker.create_from_options(
            vision.HandLandmarkerOptions(base_options=_base(settings.hand_model), num_hands=2))
        self.pose = self.face = None
        if feature_set == "holistic":
            self.pose = vision.PoseLandmarker.create_from_options(
                vision.PoseLandmarkerOptions(base_options=_base(settings.pose_model)))
            self.face = vision.FaceLandmarker.create_from_options(
                vision.FaceLandmarkerOptions(base_options=_base(settings.face_model),
                                             output_face_blendshapes=True))

    def from_bgr(self, frame_bgr: np.ndarray) -> np.ndarray | None:
        """Return the feature vector, or None when no hand is visible.

        Frames without hands are skipped in BOTH training and live use, so a
        sign is "the frames in which the hands are visible".
        """
        h, w = frame_bgr.shape[:2]
        image = mp.Image(image_format=mp.ImageFormat.SRGB,
                         data=cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
        with self._lock:
            hands = self.hands.detect(image)
            if not hands.hand_landmarks:
                return None
            parts = [hand_features(hands, w, h)]
            if self.feature_set == "holistic":
                pose = self.pose.detect(image).pose_landmarks
                parts.append(body_values(pose[0] if pose else None, w, h))
                expr = np.zeros(FACE_DIM, np.float32)
                faces = self.face.detect(image).face_blendshapes
                if faces:
                    scores = [c.score for c in faces[0]][:FACE_DIM]
                    expr[:len(scores)] = scores
                parts.append(expr)
        return np.concatenate(parts).astype(np.float32)

    def from_jpeg(self, data: bytes) -> np.ndarray | None:
        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError("The uploaded file is not a readable image.")
        return self.from_bgr(frame)


def sequence_to_vector(frames: np.ndarray, feature_set: str) -> np.ndarray:
    """Keep the columns the model was trained on, then build the fixed-length
    sequence vector (resample to 16 steps + motion: frame differences, wrist
    movement and speed). See train_utils.to_vector."""
    frames = np.asarray(frames, dtype=np.float32)[:, :FEATURE_SETS[feature_set]]
    return to_vector(frames)
