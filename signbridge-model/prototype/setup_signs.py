"""concepts.json eke signs train karala, reply videos copy karanawa.
python setup_signs.py "C:\\path\\Dataset - Original" """
import json, shutil, subprocess, sys
from pathlib import Path

root = Path(sys.argv[1])
with open("../slsl/rag/knowledge_base/concepts.json", encoding="utf-8") as f:
    concepts = json.load(f)

subprocess.run([sys.executable, "train_signs.py", *concepts], check=True)

Path("../data/sign_videos").mkdir(exist_ok=True)
for name, c in concepts.items():
    videos = sorted(p for p in root.glob(f"*/{name}/**/*")
                    if p.suffix.lower() in {".mp4", ".mov"})
    if videos:
        shutil.copy(videos[0], Path("../data/sign_videos") / c["video"])
        print("Copy:", videos[0].name, "->", c["video"])
    else:
        print("Video naha:", name)
