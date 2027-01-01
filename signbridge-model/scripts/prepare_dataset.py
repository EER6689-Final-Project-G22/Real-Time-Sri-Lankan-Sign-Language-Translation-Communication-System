"""Prepare the selected SSL400 classes for training and the web app.

    python -m scripts.prepare_dataset                 # landmarks + sign videos
    python -m scripts.prepare_dataset --videos-only   # only copy/convert sign videos
    python -m scripts.prepare_dataset --workers 2     # fewer CPU processes

1. Landmark extraction: every frame of every selected video -> MediaPipe
   hands + pose + face -> 220 values per frame (frames without hands skipped)
   -> data/processed/sequences_holistic.npz  (+ artifacts/reports/dataset_summary.json)
2. Sign videos: one real dataset clip per approved concept in concepts.json
   -> data/sign_videos/<Concept>.mp4 (H.264, plays in every browser)
"""
from __future__ import annotations

import argparse
import sys

sys.stdout.reconfigure(encoding="utf-8")

from slsl.recognition import dataset  # noqa: E402
from slsl.rag.knowledge import load_knowledge_base  # noqa: E402
from slsl.rag.videos import prepare_videos  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--videos-only", action="store_true")
    args = ap.parse_args()

    if not args.videos_only:
        dataset.prepare(dataset.load_selection(), workers=args.workers)

    print("\nCopying one sign video per approved concept...")
    status = prepare_videos(load_knowledge_base(), dataset.find_videos)
    for cid, s in status.items():
        print(f"  {cid:12} {s}")
    ok = sum(s in ("copied", "exists") for s in status.values())
    print(f"{ok}/{len(status)} concepts have a sign video.")


if __name__ == "__main__":
    main()
