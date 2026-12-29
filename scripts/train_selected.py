"""Train and evaluate the SLSL recognition model on the selected sign classes.

    python -m scripts.train_selected                  # use processed data (or extract it first)
    python -m scripts.train_selected --models extratrees      # only the baseline
    python -m scripts.train_selected --target-precision 0.9   # threshold calibration goal

Steps
 1. Load the selected classes (data/selected_signs.json).
 2. Load the landmark sequences made by prepare_dataset.py
    (runs the extraction automatically if they do not exist yet).
 3. Split by VIDEO into train / validation / test (stratified, fixed seed).
    One video is one sample, so frames of the same video never appear in two
    splits (no frame-level leakage).
 4. Train every candidate model (ExtraTrees, GRU) x feature set (hands,
    holistic) on train, compare on VALIDATION, pick the best.
 5. Calibrate the confidence threshold on validation: the lowest threshold at
    which accepted predictions reach the target precision.
 6. Report on the untouched TEST split: accuracy, precision, recall, F1,
    confusion matrix, top-5, and how many signs of UNSEEN classes are refused.
 7. Retrain the chosen model on train+validation and save it with its
    threshold and metadata to artifacts/models/slsl_recognizer.joblib.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime

import joblib
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split

sys.stdout.reconfigure(encoding="utf-8")

from slsl.recognition import dataset  # noqa: E402
from slsl.config import settings  # noqa: E402
from slsl.recognition.features import FEATURE_SETS  # noqa: E402
from slsl.recognition.models import MODELS  # noqa: E402
from slsl.recognition.service import MODEL_FILE  # noqa: E402

SEED = 1


def top_k(probs, classes, y, k):
    top = classes[np.argsort(probs, 1)[:, ::-1][:, :k]]
    return float(np.mean([t in row for t, row in zip(y, top)]))


def calibrate(probs, classes, y, unknown_probs, target):
    """Confidence threshold, chosen on VALIDATION data only.

    Maximises (share of known signs answered correctly) + (share of signs from
    unseen classes refused) - Youden's J - among thresholds whose answered
    known signs reach `target` precision. Without the unseen-class term a model
    that is accurate on known signs would get a near-zero threshold and would
    then "recognise" any movement as one of the 28 signs."""
    conf, ok = probs.max(1), classes[probs.argmax(1)] == y
    u = unknown_probs.max(1)
    best_t, best_j = 0.5, -1.0
    for t in np.round(np.arange(0.10, 0.96, 0.01), 2):
        keep = conf >= t
        if not keep.any() or ok[keep].mean() < target:
            continue
        j = float((keep & ok).mean() + (u < t).mean())
        if j > best_j + 1e-9:
            best_t, best_j = float(t), j
    return best_t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="extratrees,gru")
    ap.add_argument("--target-precision", type=float, default=0.90)
    args = ap.parse_args()

    selection = dataset.load_selection()
    data = dataset.load_or_prepare(selection)
    seqs, labels, unknown = data["sequences"], np.array(data["labels"]), data["unknown"]
    feature_sets = [fs for fs in FEATURE_SETS if FEATURE_SETS[fs] <= data["dim"]]
    print(f"Data: {len(seqs)} videos, {len(set(labels))} classes, per-frame dim {data['dim']} "
          f"({data['source']})")
    counts = {s: int((labels == s).sum()) for s in sorted(set(labels))}
    print("Videos per class:", counts)

    rng = np.random.default_rng(SEED)

    def expand(ids):
        """Training sequences + augmented copies (training split only)."""
        X, Y = [], []
        for i in ids:
            for a in dataset.augment(seqs[i], rng):
                X.append(a)
                Y.append(labels[i])
        return X, np.array(Y)

    idx = np.arange(len(seqs))
    trval, test = train_test_split(idx, test_size=0.2, stratify=labels, random_state=SEED)
    train, val = train_test_split(trval, test_size=0.2, stratify=labels[trval], random_state=SEED)
    pick = lambda ids: [seqs[i] for i in ids]  # noqa: E731
    # Unseen-class videos: half of the classes calibrate the threshold, the
    # other half are only used to TEST rejection.
    unk_classes = sorted({u[0] for u in unknown})
    calib_cls = set(unk_classes[::2])
    unk_calib = [u[1] for u in unknown if u[0] in calib_cls]
    unk_test = [u[1] for u in unknown if u[0] not in calib_cls]
    print(f"Split by video: train {len(train)}, validation {len(val)}, test {len(test)}; "
          f"unseen-class videos: {len(unk_calib)} calibration / {len(unk_test)} test\n")

    # ---- 4. compare candidates on validation (and record test for the report)
    results = []
    for name in args.models.split(","):
        for fs in feature_sets:
            t0 = time.time()
            m = MODELS[name](fs).fit(*expand(train))
            secs = round(time.time() - t0, 1)
            pv, pt = m.predict_proba(pick(val)), m.predict_proba(pick(test))
            r = {"model": m.name, "key": name, "feature_set": fs, "train_seconds": secs,
                 "val_accuracy": float(np.mean(m.classes_[pv.argmax(1)] == labels[val])),
                 "accuracy": float(np.mean(m.classes_[pt.argmax(1)] == labels[test])),
                 "top5_accuracy": top_k(pt, m.classes_, labels[test], 5),
                 "macro_f1": float(precision_recall_fscore_support(
                     labels[test], m.classes_[pt.argmax(1)], average="macro", zero_division=0)[2]),
                 "_model": m, "_pv": pv, "_pt": pt}
            results.append(r)
            print(f"{m.name:10} {fs:8}  val {r['val_accuracy']:.3f}  test {r['accuracy']:.3f}  "
                  f"top5 {r['top5_accuracy']:.3f}  F1 {r['macro_f1']:.3f}  ({secs}s)")
    best = max(results, key=lambda r: r["val_accuracy"])
    best["selected"] = True
    m, classes = best["_model"], best["_model"].classes_
    print(f"\nSelected on validation: {best['model']} + {best['feature_set']} features")

    # ---- 5. threshold
    threshold = calibrate(best["_pv"], classes, labels[val], m.predict_proba(unk_calib), args.target_precision)

    # ---- 6. test report
    pt = best["_pt"]
    pred = classes[pt.argmax(1)]
    y = labels[test]
    rep = classification_report(y, pred, output_dict=True, zero_division=0)
    cm = confusion_matrix(y, pred, labels=classes)
    accepted = pt.max(1) >= threshold
    rejection = {"threshold": threshold, "target_precision": args.target_precision,
                 "test_accepted": float(accepted.mean()),
                 "test_precision_when_accepted": float(np.mean(pred[accepted] == y[accepted])) if accepted.any() else None,
                 "unknown_videos": len(unk_test), "unknown_classes": len(unk_classes) - len(calib_cls),
                 "unknown_rejected": None,
                 "method": "Youden J on validation + half of the unseen classes; reported on the other half"}
    if unk_test:
        pu = m.predict_proba(unk_test)
        rejection["unknown_rejected"] = float(np.mean(pu.max(1) < threshold))
    print(classification_report(y, pred, zero_division=0))
    print(f"Test accuracy {best['accuracy']:.3f} | top-5 {best['top5_accuracy']:.3f} | macro F1 {best['macro_f1']:.3f}")
    refused = rejection["unknown_rejected"]
    print(f"Threshold {threshold}: answers {rejection['test_accepted']:.1%} of test signs, "
          f"precision {rejection['test_precision_when_accepted'] or 0:.1%}; "
          f"unseen-class signs refused: {'n/a' if refused is None else f'{refused:.1%}'}")

    # ---- 7. final model on train + validation
    sessions = cross_session(seqs, labels, data["session_keys"], best, expand)
    final = MODELS[best["key"]](best["feature_set"]).fit(*expand(trval))
    info = {"model_name": best["model"], "classes": [str(c) for c in final.classes_],
            "n_train": int(len(trval)), "n_test": int(len(test)),
            "split_note": "stratified 64/16/20 train/validation/test by video, seed 1; "
                          "signer IDs are not available in SSL400, so the same person can appear in train and test",
            "data_source": data["source"], "trained_at": datetime.now().isoformat(timespec="seconds"),
            "test_metrics": {"accuracy": best["accuracy"], "top5_accuracy": best["top5_accuracy"],
                             "macro_f1": best["macro_f1"]}}
    settings.model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": final, "feature_set": best["feature_set"], "threshold": threshold, "info": info},
                settings.model_dir / MODEL_FILE, compress=3)

    settings.report_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "selected_model": best["model"], "feature_set": best["feature_set"],
        "comparison": [{k: v for k, v in r.items() if not k.startswith("_")} for r in results],
        "samples": {"train": int(len(train)), "validation": int(len(val)), "test": int(len(test)),
                    "per_class": counts},
        "test_accuracy": best["accuracy"], "test_top5_accuracy": best["top5_accuracy"],
        "macro": rep["macro avg"], "weighted": rep["weighted avg"],
        "per_class": {k: v for k, v in rep.items() if k in set(classes)},
        "confusion_matrix": {"labels": [str(c) for c in classes], "matrix": cm.tolist()},
        "cross_session": sessions,
        "augmentation": "train only: mirror, random start/end crop (up to 20%), landmark jitter; 6 copies per video",
        "rejection": rejection, "split_note": info["split_note"], "data_source": data["source"],
    }
    (settings.report_dir / "recognition_evaluation.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    save_confusion_png(cm, classes)
    print(f"\nSaved model  -> {settings.model_dir / MODEL_FILE}")
    print(f"Saved report -> {settings.report_dir / 'recognition_evaluation.json'} (+ confusion_matrix.png)")


def cross_session(seqs, labels, keys, best, expand):
    """Harder, more realistic test. SSL400 has no signer IDs, so videos are
    grouped into approximate recording sessions (same room/person look alike in
    the first frame) and whole sessions are held out (GroupKFold). A model that
    only memorised a person or background scores much lower here."""
    from sklearn.cluster import AgglomerativeClustering
    from sklearn.model_selection import GroupKFold
    groups = AgglomerativeClustering(n_clusters=None, distance_threshold=6.0,
                                     linkage="average").fit_predict(keys)
    n_groups = len(set(groups))
    correct, total, top5 = 0, 0, 0
    for tr, te in GroupKFold(5).split(seqs, labels, groups):
        m = MODELS[best["key"]](best["feature_set"]).fit(*expand(tr))
        p = m.predict_proba([seqs[i] for i in te])
        correct += int(np.sum(m.classes_[p.argmax(1)] == labels[te]))
        top5 += int(round(top_k(p, m.classes_, labels[te], 5) * len(te)))
        total += len(te)
    out = {"sessions_found": n_groups, "folds": 5, "accuracy": correct / total, "top5_accuracy": top5 / total,
           "note": "approximate sessions from first-frame similarity; whole sessions held out"}
    print(f"Cross-session (GroupKFold over {n_groups} approximate sessions): "
          f"accuracy {out['accuracy']:.3f}, top-5 {out['top5_accuracy']:.3f}")
    return out


def save_confusion_png(cm, classes):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, ax = plt.subplots(figsize=(11, 10))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(classes)), classes, rotation=90, fontsize=8)
    ax.set_yticks(range(len(classes)), classes, fontsize=8)
    for i in range(len(classes)):
        for j in range(len(classes)):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=7,
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title("SLSL recognition - confusion matrix (test split)")
    fig.tight_layout()
    fig.savefig(settings.report_dir / "confusion_matrix.png", dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    main()
