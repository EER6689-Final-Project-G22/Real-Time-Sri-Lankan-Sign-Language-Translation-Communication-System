import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report

df = pd.read_csv("landmarks.csv")
cols = [f"f{i}" for i in range(130)]
signers = sorted(df.signer.unique())
if len(signers) < 2:
    raise SystemExit("Signers 2 denek wath ona")

def new_model():
    return RandomForestClassifier(n_estimators=200, random_state=1)

# Ek signer kenek pasekata thiyala test karanawa
for s in signers:
    tr, te = df[df.signer != s], df[df.signer == s]
    m = new_model().fit(tr[cols].values, tr.label)
    print("Test signer:", s)
    print(classification_report(te.label, m.predict(te[cols].values), zero_division=0))

joblib.dump(new_model().fit(df[cols].values, df.label), "model.joblib")
print("model.joblib save una")
