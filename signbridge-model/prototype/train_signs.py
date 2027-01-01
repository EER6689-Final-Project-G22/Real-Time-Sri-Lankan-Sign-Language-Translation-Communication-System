"""python train_signs.py                  -> sign names list
python train_signs.py "Name1" "Name2"  -> e signs walata train karanawa"""
import re, sys
from pathlib import PurePosixPath
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report

def sign_name(video):
    p = PurePosixPath(video).parts
    if len(p) >= 3:                      # Category/Sign/.../file
        return p[1]
    return re.sub(r"[\s_\-\(\)\d]+$", "", PurePosixPath(video).stem)

df = pd.read_csv("landmarks.csv")
df["category"] = df.label
df["label"] = df.video.map(sign_name)
wanted = sys.argv[1:]
if not wanted:
    for cat, g in df.groupby("category"):
        print(f"\n[{cat}]", ", ".join(sorted(g.label.unique())))
    print("\nExample path:", df.video.iloc[0])
    raise SystemExit

missing = [w for w in wanted if w not in set(df.label)]
if missing or len(wanted) < 2:
    raise SystemExit(f"Signs 2kwath hariyata denna. Naha: {missing}")
# Wena signs walin sample ekak "OTHER" (nodanna) class ekata
chosen = df[df.label.isin(wanted)]
rest = df[~df.label.isin(wanted)]
if len(rest):
    rest = rest.sample(min(len(rest), len(chosen)), random_state=1).assign(label="OTHER")
df = pd.concat([chosen, rest])
cols = [f"f{i}" for i in range(130)]

def new_model():
    return RandomForestClassifier(n_estimators=200, random_state=1)

# Sign ekakin files 20% k test walata
files = df[["label", "video"]].drop_duplicates()
test = files.groupby("label").sample(frac=0.2, random_state=1).video
tr, te = df[~df.video.isin(test)], df[df.video.isin(test)]
if len(te):
    m = new_model().fit(tr[cols].values, tr.label)
    print(classification_report(te.label, m.predict(te[cols].values), zero_division=0))
    print("Me score eka aluth signer kenek gana kiyanne naha.")
joblib.dump(new_model().fit(df[cols].values, df.label), "model.joblib")
print("model.joblib save una:", ", ".join(wanted))
