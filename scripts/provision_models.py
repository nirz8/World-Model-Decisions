"""Explicit, pinned HF download plan. Default is metadata-only dry run."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from wmd.assets import verify_model_assets

p = argparse.ArgumentParser()
p.add_argument("--download", action="store_true", help="Download the explicitly locked inference assets (~4.9GB)")
p.add_argument("--root", type=Path, default=ROOT/"models")
args = p.parse_args()
lock_path = ROOT/"configs/assets.lock.json"
lock = json.loads(lock_path.read_text())
if args.download and not lock["tokenizer"]["files"][0].get("sha256"):
    raise SystemExit("Resolve the authorized tokenizer content hash in assets.lock.json before downloading")
for group, names in [("policy", ["Cosmos-Policy-RoboCasa-Predict2-2B.pt", "robocasa_dataset_statistics.json", "robocasa_t5_embeddings.pkl"]),
                     ("tokenizer", ["tokenizer/tokenizer.pth"])]:
    item=lock[group]
    cmd=["hf", "download", item["repo"], *names, "--revision", item["revision"],
         "--local-dir", str(args.root/"policy" if group=="policy" else args.root)]
    if not args.download: cmd += ["--dry-run"]
    subprocess.run(cmd, check=True)
if args.download:
    print(json.dumps(verify_model_assets(args.root, lock_path), indent=2))
