"""Fetch locked source only; preserve existing checkouts and never reset them."""
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
lock = json.loads((ROOT / "configs/sources.lock.json").read_text())
env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
for source in lock["sources"]:
    path = ROOT / source["planned_location"]
    if not path.exists():
        path.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(path)], check=True)
        subprocess.run(["git", "-C", str(path), "remote", "add", "origin", source["repository"] + ".git"], check=True)
        subprocess.run(["git", "-C", str(path), "fetch", "--depth", "1", "origin", source["commit"]], check=True, env=env)
        subprocess.run(["git", "-C", str(path), "checkout", "--detach", source["commit"]], check=True, env=env)
    actual = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(path), "status", "--porcelain"], text=True).strip()
    if actual != source["commit"] or dirty:
        raise RuntimeError(f"Checkout differs from lock: {path}; preserve and investigate")
    print(source["planned_location"], actual, "clean")
