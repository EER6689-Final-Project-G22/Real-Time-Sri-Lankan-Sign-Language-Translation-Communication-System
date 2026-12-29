"""Evaluate the Sinhala -> SLSL RAG pipeline on slsl/rag/knowledge_base/rag_eval.json.

    python -m slsl.rag.evaluate                       # current EMBEDDING_MODEL
    python -m slsl.rag.evaluate --compare             # LaBSE vs multilingual-E5
    python -m slsl.rag.evaluate --tune                # pick thresholds on the dev split

Metrics
  Retrieval top-1 / top-3 : a correct concept is ranked 1st / in the top 3
                            (positive and number cases only).
  Auto-play accuracy      : status "match" AND the concept is correct.
  Safe outcome rate       : the pipeline did nothing wrong: correct match,
                            or "uncertain" with the correct concept on top
                            (officer confirms), or no match when none exists.
  No-match accuracy       : negation / out-of-domain cases that were refused.
  Wrong auto-play         : a video would play for the wrong meaning (the
                            most harmful error; should be 0).
Results are saved to artifacts/reports/rag_evaluation.json.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import replace

sys.stdout.reconfigure(encoding="utf-8")

from slsl import config  # noqa: E402
from slsl.rag.knowledge import load_knowledge_base  # noqa: E402


def run(service, cases):
    rows = []
    for case in cases:
        r = service.query(case["text"])
        exp = set(case["expected"])
        ranked = [c.concept_id for c in r.candidates]
        rows.append({
            **case,
            "status": r.status,
            "best": r.best.concept_id if r.best else None,
            "top3": [(c.concept_id, round(c.score, 3), c.accepted) for c in r.candidates],
            "top1_ok": bool(exp) and ranked[:1] and ranked[0] in exp,
            "top3_ok": bool(exp) and bool(exp & set(ranked)),
            "safe": (r.status == "no_match") if not exp else (
                (r.status == "match" and r.best.concept_id in exp and case["kind"] != "number")
                or (r.status == "uncertain" and r.best.concept_id in exp)),
            "wrong_autoplay": r.status == "match" and (not exp or r.best.concept_id not in exp)
                              or (case["kind"] == "number" and r.status == "match"),
        })
    return rows


def summarise(rows):
    pos = [r for r in rows if r["expected"]]
    neg = [r for r in rows if not r["expected"]]
    plain = [r for r in pos if r["kind"] != "number"]
    pct = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731
    return {
        "cases": len(rows), "positive_cases": len(pos), "no_match_cases": len(neg),
        "retrieval_top1_%": pct(sum(bool(r["top1_ok"]) for r in pos), len(pos)),
        "retrieval_top3_%": pct(sum(r["top3_ok"] for r in pos), len(pos)),
        "autoplay_correct_%": pct(sum(r["status"] == "match" and r["best"] in r["expected"] for r in plain), len(plain)),
        "safe_outcome_%": pct(sum(r["safe"] for r in rows), len(rows)),
        "no_match_accuracy_%": pct(sum(r["status"] == "no_match" for r in neg), len(neg)),
        "wrong_autoplay": sum(r["wrong_autoplay"] for r in rows),
        "mean_top1_similarity_positive": round(sum(r["top3"][0][1] for r in pos) / len(pos), 3),
        "mean_top1_similarity_no_match": round(sum(r["top3"][0][1] for r in neg) / len(neg), 3) if neg else None,
    }


def build(model_name=None, match=None, uncertain=None):
    from slsl.rag import service as rag
    s = config.settings
    s = replace(s, embedding_model=model_name or s.embedding_model,
                rag_match_threshold=match if match is not None else s.rag_match_threshold,
                rag_uncertain_threshold=uncertain if uncertain is not None else s.rag_uncertain_threshold)
    rag.settings = s  # the service reads its module-level settings
    kb = load_knowledge_base()
    return rag.RagService(kb, video_lookup=lambda cid: f"/videos/{cid}")  # evaluation ignores files


def tune(service, dev):
    """Grid-search the two thresholds on the DEV split only. Objective: most
    safe outcomes, then most correct auto-plays, with zero wrong auto-plays."""
    from slsl.rag import service as rag
    best = None
    for unc in [x / 100 for x in range(30, 71, 2)]:
        for match in [x / 100 for x in range(int(unc * 100), 91, 2)]:
            rag.settings = replace(rag.settings, rag_match_threshold=match, rag_uncertain_threshold=unc)
            s = summarise(run(service, dev))
            key = (s["wrong_autoplay"] == 0, s["safe_outcome_%"], s["autoplay_correct_%"] or 0)
            if best is None or key > best[0]:
                best = (key, match, unc, s)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", action="store_true", help="compare embedding models")
    ap.add_argument("--tune", action="store_true", help="tune thresholds on the dev split")
    args = ap.parse_args()
    if os.getenv("ANTHROPIC_API_KEY") and config.settings.rag_use_llm != "off":
        print("Note: ANTHROPIC_API_KEY is set, so results include Claude re-ranking.\n")

    cases = json.loads(config.settings.rag_eval_file.read_text(encoding="utf-8"))
    dev = [c for c in cases if c["split"] == "dev"]
    test = [c for c in cases if c["split"] == "test"]
    models = (["sentence-transformers/LaBSE", "intfloat/multilingual-e5-small"]
              if args.compare else [config.settings.embedding_model])
    report = {}
    for name in models:
        service = build(name)
        entry = {}
        if args.tune or args.compare:
            _, match, unc, dev_s = tune(service, dev)
            entry["tuned_thresholds"] = {"match": match, "uncertain": unc, "dev": dev_s}
            from slsl.rag import service as rag
            rag.settings = replace(rag.settings, rag_match_threshold=match, rag_uncertain_threshold=unc)
        rows = run(service, test)
        entry.update({"model": name,
                      "thresholds": {"match": service_settings().rag_match_threshold,
                                     "uncertain": service_settings().rag_uncertain_threshold},
                      "test": summarise(rows), "all": summarise(run(service, cases)),
                      "rows": run(service, cases)})
        report[name] = entry
        print(f"=== {name}")
        print("thresholds:", entry["thresholds"])
        if "tuned_thresholds" in entry:
            print("dev  :", entry["tuned_thresholds"]["dev"])
        print("test :", entry["test"])
        print("all  :", entry["all"])
        if not args.compare:
            print(f"\n{'input':38} {'expected':22} {'status':10} top-3 (score, accepted)")
            for r in entry["rows"]:
                mark = "OK " if r["safe"] else "XX "
                print(mark + f"{r['text'][:35]:35} {'/'.join(r['expected']) or 'NONE':22} {r['status']:10} "
                      + ", ".join(f"{c}({s:.2f}{'' if a else ' x'})" for c, s, a in r["top3"]))
    config.settings.report_dir.mkdir(parents=True, exist_ok=True)
    out = config.settings.report_dir / ("rag_model_comparison.json" if args.compare else "rag_evaluation.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nSaved:", out)


def service_settings():
    from slsl.rag import service as rag
    return rag.settings


if __name__ == "__main__":
    main()
