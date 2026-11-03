"""CPU-only configuration, plugin loading and auditable job envelopes."""
import hashlib
import importlib
import json
import math
from numbers import Real
from pathlib import Path
from .ports import Interface, require_compatible


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def load_plugin(reference, **kwargs):
    """Load operator-controlled code, never names received in an untrusted artifact."""
    module, name = reference.split(":", 1)
    return getattr(importlib.import_module(module), name)(**kwargs)


def validate_plan(plan):
    if plan["schema_version"] != "wmd.plan.v1":
        raise ValueError("Unsupported plan version")
    require_compatible(Interface(**plan["model"]["interface"]), Interface(**plan["simulator"]["interface"]))
    h = plan["model"]["interface"]["forecast_steps"]
    steps = plan["execution"]["steps"]
    if type(h) is not int or h < 1 or type(steps) is not int or not 1 <= steps <= h:
        raise ValueError("Invalid execution horizon")
    if plan["purpose"] == "matched_forecast":
        if steps != h or plan["execution"]["continuation"] != "none":
            raise ValueError("A matched forecast requires the full original chunk without replanning")
    elif plan["purpose"] != "prefix_utility":
        raise ValueError("Unknown experiment purpose")
    if plan["qualification"]["status"] not in {"unqualified", "qualified"}:
        raise ValueError("Unknown qualification status")
    return digest(plan)


def require_collection_ready(plan):
    validate_plan(plan)
    required = {"model_joint_path", "restoration", "render_lifecycle", "direct_policy"}
    q = plan["qualification"]
    if q["status"] != "qualified" or not required.issubset(q.get("evidence", {})):
        raise ValueError("Collection blocked: runtime qualification evidence is incomplete")
    for key in required:
        if not q["evidence"][key]:
            raise ValueError(f"Missing qualification reference: {key}")


class ArgmaxSelector:
    def select(self, candidate_ids, scores):
        if not candidate_ids or len(candidate_ids) != len(scores) or len(set(candidate_ids)) != len(candidate_ids):
            raise ValueError("Nonempty, unique candidate IDs must align with scores")
        if any(isinstance(x, bool) or not isinstance(x, Real) or not math.isfinite(x) for x in scores):
            raise ValueError("Scores must be finite numbers")
        return candidate_ids[max(range(len(scores)), key=lambda i: scores[i])]


def write_manifest(path, kind, payload, provenance):
    """Exclusive creation: a repeated job cannot overwrite earlier evidence."""
    record = {"schema_version": "wmd.artifact.v1", "kind": kind, "payload": payload, "provenance": provenance}
    record["digest"] = digest(record)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")
    return record
