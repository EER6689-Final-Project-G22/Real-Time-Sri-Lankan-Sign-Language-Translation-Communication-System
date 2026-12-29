import re
from pathlib import PurePosixPath
import numpy as np

def sign_name(video):
    p = PurePosixPath(video).parts
    if len(p) >= 3:
        return p[1]
    return re.sub(r"[\s_\-\(\)\d]+$", "", PurePosixPath(video).stem)

def to_vector(frames, steps=16):
    """Ath hadaya + chalanaya (dishawa saha wegaya)."""
    f = np.asarray(frames, dtype=np.float32)
    t = np.linspace(0, len(f) - 1, steps)
    f = np.stack([np.interp(t, np.arange(len(f)), f[:, j]) for j in range(f.shape[1])], 1)
    wrist = f[:, [0, 1, 65, 66]]
    seen = np.abs(wrist) > 0
    centre = (wrist * seen).sum(0) / np.maximum(seen.sum(0), 1)
    move = (wrist - centre) * seen * 5
    speed = np.diff(wrist, axis=0) * (seen[1:] & seen[:-1]) * 10
    return np.concatenate([f.ravel(), np.diff(f, axis=0).ravel(),
                           move.ravel(), speed.ravel()]).astype(np.float32)
