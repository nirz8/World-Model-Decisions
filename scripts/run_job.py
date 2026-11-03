"""Run an explicitly bounded host command, optionally detached from SSH."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from wmd.jobs import execute, launch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job-id")
    parser.add_argument("--timeout-seconds", type=float)
    parser.add_argument("--detach", action="store_true")
    parser.add_argument("--root", type=Path, default=ROOT / "outputs/jobs")
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.worker:
        result = execute(args.worker)
    else:
        if not args.job_id or args.timeout_seconds is None:
            parser.error("--job-id and --timeout-seconds are required")
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        if not command:
            parser.error("Supply a command after --")
        directory, result = launch(args.root, args.job_id, command, args.timeout_seconds,
                                   ROOT, __file__, detach=args.detach)
        print(json.dumps({"job_dir": str(directory), "detached": args.detach}))
    if result:
        print(json.dumps(result))
        return 0 if result["state"] == "succeeded" else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
