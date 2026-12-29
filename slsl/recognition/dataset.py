"""SSL400 dataset: inspection, class selection, landmark extraction, storage.

SSL400 layout (Kaggle "yohanabhishek/ssl400-dynamic-sri-lankan-sign-language-dataset"):
    Dataset - Original/<Category>/<Sign>/<Sign>_<NNN>.mp4|.mov   <- used here
    Dataset - MP - VID/...   videos with the MediaPipe skeleton drawn (not used)
    Dataset - MP - CSV/...   the authors' own landmark CSVs (not used: we extract
                             our own so training and live use the SAME code)
Every clip is 10 fps x 32 frames (3.2 s), 512x512 with black bars, one signer.
The dataset does NOT include signer IDs or an official train/test split.
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path, PurePosixPath

import numpy as np

from ..config import settings

VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv"}
PROCESSED_FILE = "sequences_holistic.npz"


# ------------------------------------------------------------------ inspection
def index_dataset(root: Path | None = None) -> list[dict]:
    """All original videos as {path, category, sign, take}."""
    root = Path(root or settings.dataset_path)
    if not root.is_dir():
        raise FileNotFoundError(
            f"Dataset folder not found: {root}\n"
            "Download SSL400 from Kaggle (see README, 'Dataset') and set DATASET_PATH in .env.")
    rows = []
    for p in sorted(root.rglob("*")):
        if p.suffix.lower() not in VIDEO_EXT or not p.is_file():
            continue
        rel = p.relative_to(root).parts
        if len(rel) < 3:
            continue
        m = re.search(r"_(\d+)$", p.stem)
        rows.append({"path": p, "category": rel[0], "sign": rel[1], "take": int(m.group(1)) if m else 0})
    if not rows:
        raise FileNotFoundError(f"No videos found under {root} (expected <Category>/<Sign>/<file>.mp4).")
    return rows


def class_counts(rows) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in rows:
        c = out.setdefault(r["sign"], {"category": r["category"], "videos": 0})
        c["videos"] += 1
    return out


def find_videos(sign: str, root: Path | None = None) -> list[Path]:
    """Videos of one sign; .mp4 first (plays in browsers without conversion)."""
    root = Path(root or settings.dataset_path)
    vids = [p for p in root.glob(f"*/{sign}/*") if p.suffix.lower() in VIDEO_EXT]
    return sorted(vids, key=lambda p: (p.suffix.lower() != ".mp4", p.name))


def load_selection() -> dict:
    path = settings.selected_signs_file
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run: python -m scripts.inspect_dataset --select")
    sel = json.loads(path.read_text(encoding="utf-8"))
    if len(sel["signs"]) < 20:
        raise ValueError("Select at least 20 sign classes.")
    return sel


# ------------------------------------------------------------------ extraction
_worker_extractor = None


def _init_worker():
    global _worker_extractor
    import os
    os.environ.setdefault("GLOG_minloglevel", "2")
    from .features import FrameFeatureExtractor
    _worker_extractor = FrameFeatureExtractor("holistic")


def extract_video(path: str, step: int) -> np.ndarray:
    """Per-frame holistic features of the frames where a hand is visible."""
    import cv2
    cap, frames, n = cv2.VideoCapture(path), [], 0
    if not cap.isOpened():
        raise IOError(f"OpenCV cannot open {path} (non-ASCII path? unsupported codec?)")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if n % step == 0:
            f = _worker_extractor.from_bgr(frame)
            if f is not None:
                frames.append(f)
        n += 1
    cap.release()
    return np.asarray(frames, dtype=np.float32).reshape(-1, 220)


def _job(path: str, step: int):
    return path, extract_video(path, step)


def session_key(path: Path) -> np.ndarray:
    """Tiny grey thumbnail of the first frame. Videos recorded in the same room
    by the same person look alike, so clustering these thumbnails gives
    approximate 'recording session' groups (SSL400 has no signer IDs)."""
    import cv2
    cap = cv2.VideoCapture(str(path))
    ok, frame = cap.read()
    cap.release()
    if not ok:
        return np.zeros(256, np.float32)
    g = cv2.cvtColor(cv2.resize(frame, (16, 16), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    g = g.astype(np.float32).ravel()
    return (g - g.mean()) / (g.std() + 1e-6)


def prepare(selection: dict, workers: int = 4, unknown_per_class: int = 6, unknown_classes: int = 30) -> dict:
    """Extract landmark sequences for the selected classes (+ a few videos of
    other classes, used only to test 'unknown sign' rejection) and save them."""
    rows = index_dataset()
    chosen = set(selection["signs"])
    target = [r for r in rows if r["sign"] in chosen]
    missing = chosen - {r["sign"] for r in target}
    if missing:
        raise ValueError(f"Selected signs not in the dataset: {sorted(missing)}")
    # unknown-sign test set: other classes with enough videos, a few videos each
    others = sorted({r["sign"] for r in rows} - chosen)
    rng = np.random.default_rng(0)
    others = [s for s in others if sum(r["sign"] == s for r in rows) >= unknown_per_class]
    unk_signs = set(rng.choice(others, min(unknown_classes, len(others)), replace=False))
    unk = []
    for s in sorted(unk_signs):
        vids = [r for r in rows if r["sign"] == s]
        unk += [vids[i] for i in rng.choice(len(vids), unknown_per_class, replace=False)]

    jobs = target + unk
    print(f"Extracting {len(target)} videos of {len(chosen)} selected classes "
          f"+ {len(unk)} 'unknown' videos, {workers} workers, every {settings.frame_step} frame(s)...")
    feats: dict[str, np.ndarray] = {}
    with ProcessPoolExecutor(workers, initializer=_init_worker) as pool:
        futs = [pool.submit(_job, str(r["path"]), settings.frame_step) for r in jobs]
        for i, fut in enumerate(as_completed(futs), 1):
            path, f = fut.result()
            feats[path] = f
            if i % 50 == 0 or i == len(futs):
                print(f"  {i}/{len(futs)} videos", flush=True)

    def pack(items):
        keep = [r for r in items if len(feats[str(r["path"])]) >= settings.min_sign_frames]
        return keep, len(items) - len(keep)

    target, dropped = pack(target)
    unk, dropped_unk = pack(unk)
    root = settings.dataset_path
    out = {
        "paths": np.array([PurePosixPath(r["path"].relative_to(root)).as_posix() for r in target]),
        "labels": np.array([r["sign"] for r in target]),
        "sequences": np.array([feats[str(r["path"])] for r in target], dtype=object),
        "session_keys": np.stack([session_key(r["path"]) for r in target]),
        "unknown_labels": np.array([r["sign"] for r in unk]),
        "unknown_sequences": np.array([feats[str(r["path"])] for r in unk], dtype=object),
    }
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(settings.processed_dir / PROCESSED_FILE, **out)
    lengths = [len(s) for s in out["sequences"]]
    summary = {
        "dataset_path": str(root), "frame_step": settings.frame_step,
        "selected_classes": len(chosen), "videos": len(target),
        "dropped_videos_without_hands": dropped,
        "unknown_videos": len(unk), "unknown_classes": len(unk_signs), "unknown_dropped": dropped_unk,
        "frames_with_hands_per_video": {"mean": round(float(np.mean(lengths)), 1),
                                        "min": int(np.min(lengths)), "max": int(np.max(lengths))},
        "videos_per_class": {s: int((out["labels"] == s).sum()) for s in sorted(chosen)},
        "feature_layout": "220 per frame = 130 hands + 38 body pose + 52 face blendshapes",
    }
    settings.report_dir.mkdir(parents=True, exist_ok=True)
    (settings.report_dir / "dataset_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return summary


def load_processed() -> dict | None:
    path = settings.processed_dir / PROCESSED_FILE
    if not path.exists():
        return None
    z = np.load(path, allow_pickle=True)
    return {k: z[k] for k in z.files}


def load_or_prepare(selection: dict) -> dict:
    """Sequences for training: processed file, else extract from the dataset."""
    data = load_processed()
    if data is None or not set(selection["signs"]) <= set(data["labels"]):
        print("Processed landmarks not found (or outdated) -> extracting from the dataset first.")
        prepare(selection)
        data = load_processed()
    keep = np.isin(data["labels"], selection["signs"])
    return {
        "sequences": list(data["sequences"][keep]), "labels": list(data["labels"][keep]),
        "paths": list(data["paths"][keep]), "session_keys": data["session_keys"][keep],
        "unknown": list(zip(data["unknown_labels"], data["unknown_sequences"])),
        "dim": int(data["sequences"][0].shape[1]),
        "source": f"SSL400 'Dataset - Original' videos, MediaPipe holistic landmarks "
                  f"(every {settings.frame_step} frame(s) at 10 fps)",
    }


# ------------------------------------------------------------------ augmentation
# MediaPipe face blendshape order (52). Mirroring swaps each ...Left/...Right pair.
BLENDSHAPES = ("_neutral browDownLeft browDownRight browInnerUp browOuterUpLeft browOuterUpRight "
               "cheekPuff cheekSquintLeft cheekSquintRight eyeBlinkLeft eyeBlinkRight eyeLookDownLeft "
               "eyeLookDownRight eyeLookInLeft eyeLookInRight eyeLookOutLeft eyeLookOutRight eyeLookUpLeft "
               "eyeLookUpRight eyeSquintLeft eyeSquintRight eyeWideLeft eyeWideRight jawForward jawLeft "
               "jawOpen jawRight mouthClose mouthDimpleLeft mouthDimpleRight mouthFrownLeft mouthFrownRight "
               "mouthFunnel mouthLeft mouthLowerDownLeft mouthLowerDownRight mouthPressLeft mouthPressRight "
               "mouthPucker mouthRight mouthRollLower mouthRollUpper mouthShrugLower mouthShrugUpper "
               "mouthSmileLeft mouthSmileRight mouthStretchLeft mouthStretchRight mouthUpperUpLeft "
               "mouthUpperUpRight noseSneerLeft noseSneerRight").split()


def _swap_name(n):
    return n.replace("Left", "#").replace("Right", "Left").replace("#", "Right")


_FACE_PERM = np.array([BLENDSHAPES.index(_swap_name(n)) for n in BLENDSHAPES])
_POSE_PAIRS = [(1, 4), (2, 5), (3, 6), (7, 8), (9, 10), (11, 12), (13, 14), (15, 16)]


def mirror(seq: np.ndarray) -> np.ndarray:
    """Left-right mirror of a feature sequence, done directly on the features
    (same result as flipping the video): swap the two hand slots, negate x,
    swap left/right body points and left/right facial expressions.
    Used for training augmentation: it makes the model work for left-handed
    signers and for cameras that do / do not mirror the image."""
    s = np.array(seq, dtype=np.float32, copy=True)
    d = s.shape[1]
    hands = s[:, :130].reshape(len(s), 2, 65)[:, ::-1].copy()          # swap Left/Right slots
    present = np.abs(hands).sum(2, keepdims=True) > 0
    hands[:, :, 0] = np.where(present[:, :, 0], 1 - hands[:, :, 0], 0)  # wrist x (image units)
    pts = hands[:, :, 2:].reshape(len(s), 2, 21, 3)
    pts[..., 0] *= -1                                                    # relative x
    hands[:, :, 2:] = pts.reshape(len(s), 2, 63)
    s[:, :130] = hands.reshape(len(s), 130)
    if d >= 168:
        body = s[:, 130:164].reshape(len(s), 17, 2)
        body[..., 0] *= -1
        for a, b in _POSE_PAIRS:
            body[:, [a, b]] = body[:, [b, a]]
        s[:, 130:164] = body.reshape(len(s), 34)
        wr = s[:, 164:168].reshape(len(s), 2, 2)[:, ::-1].copy()
        wr[..., 0] *= -1
        s[:, 164:168] = wr.reshape(len(s), 4)
    if d >= 220:
        s[:, 168:220] = s[:, 168:220][:, _FACE_PERM]
    return s


def augment(seq: np.ndarray, rng: np.random.Generator, copies: int = 4) -> list[np.ndarray]:
    """Training-only augmentation: mirror, random start/end crop (the live user
    may not show the rest position the dataset signers show) and small jitter."""
    out = [seq, mirror(seq)]
    for _ in range(copies):
        s = mirror(seq) if rng.random() < 0.5 else seq
        n = len(s)
        a = rng.integers(0, max(1, n // 5) + 1)
        b = rng.integers(0, max(1, n // 5) + 1)
        s = s[a:n - b] if n - a - b >= settings.min_sign_frames else s
        s = s + rng.normal(0, 0.01, s.shape).astype(np.float32) * (s != 0)
        out.append(s)
    return out
