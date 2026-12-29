"""Sign okkoma, video ekama eka sample ekak widihata (chalanayath ekka)."""
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from train_utils import sign_name, to_vector

df = pd.read_csv("landmarks.csv")
cols = [f"f{i}" for i in range(130)]
X, y = [], []
for video, g in df.groupby("video", sort=False):
    X.append(to_vector(g[cols].values))
    y.append(sign_name(video))
X, y = np.array(X), np.array(y)
print("Videos:", len(y), "Signs:", len(set(y)))

# Sign ekakin videos 20% k test walata
rng = np.random.default_rng(1)
test = np.zeros(len(y), bool)
for s in set(y):
    i = np.where(y == s)[0]
    test[rng.choice(i, int(len(i) * 0.2), replace=False)] = True

def new_model():
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=300))

m = new_model().fit(X[~test], y[~test])
top5 = m.classes_[m.predict_proba(X[test]).argsort(axis=1)[:, -5:]]
print(f"Top-1 accuracy: {np.mean(top5[:, -1] == y[test]):.1%}")
print(f"Top-5 accuracy: {np.mean([t in r for t, r in zip(y[test], top5)]):.1%}")
joblib.dump(new_model().fit(X, y), "model_all.joblib")
print("model_all.joblib save una")
