"""Sign recognition models. Both share one interface:
    fit(sequences, labels) / predict_proba(sequences) / classes_

A "sequence" is the list of per-frame feature vectors of ONE sign
(frames where hands are visible), shape (n_frames, n_features).

1. ExtraTreesSign (baseline, fast, robust on small data)
   sequence -> fixed-length vector (16 resampled steps + motion features,
   train_utils.to_vector) -> ExtraTrees (an ensemble of randomised decision trees).
   Good when there are only ~20-60 videos per sign, as in SSL400.

2. GRUSign (deep learning, sequence model)
   sequence -> 16 resampled steps -> standardise -> 2-direction GRU
   (recurrent network that reads the movement in time order) -> mean over time
   -> linear layer -> softmax. Trained with noise augmentation + label smoothing
   to limit over-fitting on the small dataset.

Why not CNN-LSTM / 3D-CNN on raw pixels? They need far more data and a GPU.
Landmarks already remove background, clothing and lighting, so a light model
on landmarks is the realistic choice for ~1,000 training videos on a CPU laptop.
"""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier

from .features import sequence_to_vector

STEPS = 16


def resample(seq: np.ndarray, steps: int = STEPS) -> np.ndarray:
    seq = np.asarray(seq, dtype=np.float32)
    t = np.linspace(0, len(seq) - 1, steps)
    return np.stack([np.interp(t, np.arange(len(seq)), seq[:, j]) for j in range(seq.shape[1])], 1)


class ExtraTreesSign:
    name = "ExtraTrees"

    def __init__(self, feature_set: str, n_estimators: int = 500, seed: int = 1):
        self.feature_set = feature_set
        self.clf = ExtraTreesClassifier(n_estimators=n_estimators, random_state=seed, n_jobs=-1)

    def _x(self, seqs):
        return np.stack([sequence_to_vector(s, self.feature_set) for s in seqs])

    def fit(self, seqs, labels):
        self.clf.fit(self._x(seqs), labels)
        self.classes_ = self.clf.classes_
        return self

    def predict_proba(self, seqs):
        return self.clf.predict_proba(self._x(seqs))


class GRUSign:
    name = "GRU"

    def __init__(self, feature_set: str, hidden: int = 128, epochs: int = 80, seed: int = 1):
        from .features import FEATURE_SETS
        self.feature_set, self.dim = feature_set, FEATURE_SETS[feature_set]
        self.hidden, self.epochs, self.seed = hidden, epochs, seed

    def _net(self, n_classes):
        import torch.nn as nn

        class Net(nn.Module):
            def __init__(s, dim, hidden, n):
                super().__init__()
                s.gru = nn.GRU(dim, hidden, batch_first=True, bidirectional=True)
                s.drop = nn.Dropout(0.3)
                s.out = nn.Linear(2 * hidden, n)

            def forward(s, x):
                h, _ = s.gru(x)
                return s.out(s.drop(h.mean(1)))

        return Net(self.dim, self.hidden, n_classes)

    def _x(self, seqs):
        import torch
        x = np.stack([resample(np.asarray(s)[:, :self.dim]) for s in seqs])
        return torch.tensor((x - self.mean) / self.std, dtype=torch.float32)

    def fit(self, seqs, labels):
        import torch
        import torch.nn.functional as F
        torch.manual_seed(self.seed)
        self.classes_ = np.array(sorted(set(labels)))
        flat = np.concatenate([resample(np.asarray(s)[:, :self.dim]) for s in seqs])
        self.mean, self.std = flat.mean(0), flat.std(0) + 1e-6
        x = self._x(seqs)
        y = torch.tensor([int(np.searchsorted(self.classes_, l)) for l in labels])
        self.net = self._net(len(self.classes_))
        opt = torch.optim.AdamW(self.net.parameters(), 2e-3, weight_decay=1e-2)
        for _ in range(self.epochs):
            self.net.train()
            order = torch.randperm(len(x))
            for i in range(0, len(x), 32):
                b = order[i:i + 32]
                xb = x[b] + 0.05 * torch.randn_like(x[b])  # augmentation: landmark jitter
                loss = F.cross_entropy(self.net(xb), y[b], label_smoothing=0.1)
                opt.zero_grad()
                loss.backward()
                opt.step()
        self.net.eval()
        return self

    def predict_proba(self, seqs):
        import torch
        with torch.no_grad():
            return torch.softmax(self.net(self._x(seqs)), 1).numpy()

    # Save only the weights (the network class is built inside a method, so it
    # cannot be pickled directly); rebuild the network when loading.
    def __getstate__(self):
        state = self.__dict__.copy()
        if "net" in state:
            state["net"] = {k: v.cpu() for k, v in self.net.state_dict().items()}
        return state

    def __setstate__(self, state):
        weights = state.pop("net", None)
        self.__dict__.update(state)
        if weights is not None:
            self.net = self._net(len(self.classes_))
            self.net.load_state_dict(weights)
            self.net.eval()


MODELS = {"extratrees": ExtraTreesSign, "gru": GRUSign}
