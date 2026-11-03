import argparse
import json
from pathlib import Path
from .core import validate_plan, write_manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["host-probe", "gpu-probe", "render-probe", "sim-import-probe", "validate-plan"])
    parser.add_argument("--config", default="configs/qualification.json")
    parser.add_argument("--output")
    args = parser.parse_args()
    if args.command == "validate-plan":
        plan = json.loads(Path(args.config).read_text())
        result = {"plan_digest": validate_plan(plan), "runtime_qualified": plan["qualification"]["status"] == "qualified"}
    else:
        from . import probes
        result = getattr(probes, args.command.replace("-", "_"))()
    if args.output:
        write_manifest(args.output, args.command, result, {"scope": "engineering qualification only"})
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
