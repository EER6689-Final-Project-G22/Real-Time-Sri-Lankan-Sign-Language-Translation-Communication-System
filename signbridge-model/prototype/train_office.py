"""concepts.json eke signs witharak train karanawa + reply videos copy.
python train_office.py "Dataset - Original" """
import json, shutil, sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier
from train_utils import sign_name, to_vector

concepts = json.load(open("../slsl/rag/knowledge_base/concepts.json", encoding="utf-8"))
df = pd.read_csv("landmarks.csv")
cols = [f"f{i}" for i in range(130)]
data = [(sign_name(v), g[cols].values) for v, g in df.groupby("video", sort=False)]
data = [(s, f) for s, f in data if s in concepts]
rng = np.random.default_rng(1)

def augment(f, copies=8):
    out = [to_vector(f)]
    for _ in range(copies):
        a, b = rng.integers(0, max(1, len(f) // 6) + 1, 2)
        g = f[a:len(f) - b].copy() if len(f) - a - b >= 3 else f.copy()
        g += rng.normal(0, 0.02, g.shape) * (g != 0)
        out.append(to_vector(g))
    return out

def fit(items):
    X, y = [], []
    for s, f in items:
        v = augment(f)
        X += v
        y += [s] * len(v)
    return ExtraTreesClassifier(n_estimators=300, max_features=0.05,
                                random_state=1, n_jobs=-1).fit(np.array(X), y)

# Oya ugannapu signs 2k ho wadi nam, ewa WITHARAK train karanawa
own = []
if Path("my_samples_full.jsonl").exists():
    for line in open("my_samples_full.jsonl", encoding="utf-8"):
        x = json.loads(line)
        if x["label"] in concepts:
            own.append((x["label"], np.array(x["frames"], dtype=np.float32)))
taught = sorted({label for label, _ in own})
if len(taught) < 2:
    sys.exit("/teach page eken signs 2k wath uganwanna")
if len(taught) >= 2:
    held = []
    for label in taught:
        i = [n for n, (l, _) in enumerate(own) if l == label]
        held += list(rng.choice(i, len(i) // 5, replace=False))
    if held:
        m = fit([d for n, d in enumerate(own) if n not in held])
        ok = m.predict(np.array([to_vector(own[n][1]) for n in held]))
        print(f"Oyage webcam samples Top-1: {np.mean([a == own[n][0] for a, n in zip(ok, held)]):.1%} ({len(held)})")
    joblib.dump(fit(own), "model_all.joblib", compress=3)
    print("Train una (oya ugannapu signs witharai):", ", ".join(taught))
    sys.exit()

test = set()
for s in concepts:
    i = [n for n, (label, _) in enumerate(data) if label == s]
    test |= set(rng.choice(i, int(len(i) * 0.2), replace=False)) if i else set()
    if not i:
        print("Data naha:", s)

mine = []
if Path("my_samples_full.jsonl").exists():
    for line in open("my_samples_full.jsonl", encoding="utf-8"):
        x = json.loads(line)
        if x["label"] in concepts:
            mine.append((x["label"], np.array(x["frames"], dtype=np.float32)))
order = rng.permutation(len(mine))
held = [mine[i] for i in order[: len(mine) // 5]]
kept = [mine[i] for i in order[len(mine) // 5 :]]
m = fit([d for n, d in enumerate(data) if n not in test] + kept)
if held:
    ok = m.predict(np.array([to_vector(f) for _, f in held])) == [l for l, _ in held]
    print(f"Oyage webcam samples Top-1: {np.mean(ok):.1%} ({len(held)})")
p = m.predict_proba(np.array([to_vector(data[n][1]) for n in test]))
truth = [data[n][0] for n in test]
for k in (1, 3):
    hit = [t in m.classes_[r.argsort()[-k:]] for t, r in zip(truth, p)]
    print(f"Top-{k} accuracy: {np.mean(hit):.1%}")
joblib.dump(fit(data + mine), "model_all.joblib", compress=3)

Path("../data/sign_videos").mkdir(exist_ok=True)
for name, c in concepts.items():
    v = sorted(x for x in Path(sys.argv[1]).glob(f"*/{name}/**/*")
               if x.suffix.lower() in {".mp4", ".mov"})
    if v:
        shutil.copy(v[0], Path("../data/sign_videos") / c["video"])
print("model_all.joblib save una")
