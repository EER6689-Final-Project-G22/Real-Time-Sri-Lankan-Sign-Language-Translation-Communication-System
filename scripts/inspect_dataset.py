"""Inspect the SSL400 dataset and choose the sign classes to train.

    python -m scripts.inspect_dataset              # show categories and videos per sign
    python -m scripts.inspect_dataset --select     # write data/selected_signs.json

Selection rule: signs that are useful at a government service counter AND have
at least --min-videos videos (more examples per class = a more reliable model).
"""
from __future__ import annotations

import argparse
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from slsl.config import settings  # noqa: E402
from slsl.recognition.dataset import class_counts, index_dataset  # noqa: E402
from slsl.rag.knowledge import load_knowledge_base  # noqa: E402

# Counter-relevant signs (greetings, requests, time, places, health, family).
PREFERRED = ["Thank you", "Hello", "Good", "House", "You", "Money", "Write", "Today", "Tell",
             "Come", "Hour", "See", "Go", "Meet", "Help", "I", "Mother", "Time", "Monday", "Day",
             "Shop", "Location", "Fever", "Cough", "Telephone", "Alright", "Drink", "Eat",
             "Tomorrow", "Give", "Father", "Police", "Bank", "Hospital", "Card", "Sign", "Problem"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--select", action="store_true")
    ap.add_argument("--min-videos", type=int, default=20)
    ap.add_argument("--max-classes", type=int, default=28)
    args = ap.parse_args()

    rows = index_dataset()
    counts = class_counts(rows)
    print(f"Dataset: {settings.dataset_path}")
    print(f"{len(rows)} videos, {len(counts)} sign classes\n")
    by_cat: dict[str, list] = {}
    for sign, c in counts.items():
        by_cat.setdefault(c["category"], []).append((c["videos"], sign))
    for cat in sorted(by_cat):
        items = sorted(by_cat[cat], reverse=True)
        print(f"[{cat}] {len(items)} signs, {sum(n for n, _ in items)} videos")
        print("   " + ", ".join(f"{s} ({n})" for n, s in items[:12]) + (" ..." if len(items) > 12 else ""))
    hist = [c["videos"] for c in counts.values()]
    print(f"\nVideos per sign: min {min(hist)}, median {sorted(hist)[len(hist)//2]}, max {max(hist)}")
    print(f"Signs with >= {args.min_videos} videos: {sum(h >= args.min_videos for h in hist)}")

    if not args.select:
        return
    kb = load_knowledge_base()
    chosen = [s for s in PREFERRED if counts.get(s, {}).get("videos", 0) >= args.min_videos][:args.max_classes]
    if len(chosen) < 20:
        raise SystemExit(f"Only {len(chosen)} preferred signs have >= {args.min_videos} videos; lower --min-videos.")
    no_phrase = [s for s in chosen if s not in kb]
    if no_phrase:
        raise SystemExit(f"Add these signs to concepts.json first (Sinhala phrase needed): {no_phrase}")
    sel = {"signs": chosen,
           "videos": {s: counts[s]["videos"] for s in chosen},
           "rule": f"service-counter vocabulary with at least {args.min_videos} SSL400 videos each "
                   f"(up to {args.max_classes} classes)"}
    settings.selected_signs_file.parent.mkdir(parents=True, exist_ok=True)
    settings.selected_signs_file.write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nSelected {len(chosen)} classes -> {settings.selected_signs_file}")
    for s in chosen:
        print(f"  {s:12} {counts[s]['videos']:4} videos  {kb[s]['si']}")


if __name__ == "__main__":
    main()
