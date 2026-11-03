"""Prepare immutable kitchen assets outside the clean upstream checkout."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from wmd.kitchen_assets import assemble, fetch_archive, verify_prepared


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT / "data/robocasa")
    p.add_argument("--download", action="store_true")
    p.add_argument("--assemble", action="store_true")
    p.add_argument("--verify", action="store_true")
    args = p.parse_args()
    lock = json.loads((ROOT / "configs/kitchen-assets.lock.json").read_text())
    if args.download:
        for item in lock["archives"]:
            print(str(fetch_archive(item, args.root / "archives")), flush=True)
    if args.assemble:
        print(json.dumps(assemble(ROOT, args.root, lock), indent=2))
    elif args.verify:
        print(json.dumps(verify_prepared(args.root / "prepared", lock), indent=2))
    elif not args.download:
        print(json.dumps({"mode": "plan_only", "archives": lock["archives"],
                          "download_bytes": sum(x["size"] for x in lock["archives"]),
                          "output_root": str(args.root)}, indent=2))


if __name__ == "__main__":
    main()
