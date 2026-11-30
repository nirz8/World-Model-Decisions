"""Seal choices for narrower finish lanes, then regrade the same executed pushes."""
import argparse
from collections import Counter
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = HERE.with_name("side_contact_push_2026-11-25")
sys.path.insert(0, str(PREVIOUS))
from model import OLD, OUT, PLANS, SEEDS, best, features, freeze, read, ridge, score, sha
import evaluate

WIDTHS = (55, 60, 65, 70, 75)
REFERENCE = 75
FORECASTS = ("raw", "symmetric", "side", "side_command")
DEV = tuple(range(4800, 4816))
TEST = tuple(range(4900, 4916))
CHOICES = HERE / "choices.json"
DEV_RESULTS = HERE.with_name(OLD.name) / "results.json"


def by_origin(rows, expected):
    assert tuple(r["origin"] for r in rows) == expected
    return {r["origin"]: r for r in rows}


def fit_direct():
    inputs = read(OLD / "sealed-choices.json")
    labels = read(DEV_RESULTS)
    assert labels["seal"]["seal_sha256"] == sha(OLD / "sealed-choices.json")
    x, targets = [], []
    facts = by_origin(labels["rows"], DEV)
    for i, e in by_origin(inputs["rows"], DEV).items():
        x.append(features(e, True))
        physical = [facts[i]["physical"][p] for p in PLANS]
        assert all(not f["off_table"] for f in physical)
        targets.append([[f["post_mm"], f["finish_mm"], REFERENCE - f["final_lane_mm"]]
                        for f in physical])
    components = np.array(targets)
    coefficients = {"components": ridge(x, components), "margin": {}}
    for w in WIDTHS:
        measured = direct_scores(components, w)
        differences = measured[:, 1] - measured[:, 0]
        if w == REFERENCE:
            np.testing.assert_allclose(differences, [facts[i]["margin_wide_minus_tight_mm"] for i in DEV],
                                       atol=1e-12, rtol=0)
        coefficients["margin"][str(w)] = ridge(x, differences)
    return coefficients


def direct_scores(components, width):
    post, finish, final_distance = np.moveaxis(components, -1, 0)
    return np.minimum(np.minimum(post, finish), width - final_distance)


def narrowed_score(original_mm, marks, width):
    # All tested widths are nested inside the original. Taking this minimum
    # replaces only the lane margin and preserves the archived obstacle geometry.
    assert 0 < width <= REFERENCE
    final_y = 1000 * np.mean(np.asarray(marks)[:, 1])
    return min(original_mm, width - abs(final_y))


def choose(margins):
    return best(dict(zip(PLANS, margins, strict=True)))


def score_entry(e, weights):
    x = features(e, True)
    components = (x @ weights["components"]).reshape(2, 3)
    assert [s["seed"] for s in e["samples"]] == list(SEEDS)
    for s in e["samples"]:
        for m in FORECASTS:
            actual = [score(pose, e["initial"][2]) for pose in s["poses"][m]]
            np.testing.assert_allclose(actual, s["scores"][m], rtol=0, atol=1e-12)
    goals = {}
    for w in WIDTHS:
        margins = {}
        for m in FORECASTS:
            samples = [[narrowed_score(1000 * v, pose, w)
                        for v, pose in zip(s["scores"][m], s["poses"][m], strict=True)]
                       for s in e["samples"]]
            margins[m] = np.mean(samples, axis=0).tolist()
        margins["direct_components"] = direct_scores(components, w).tolist()
        choices = {m: choose(values) for m, values in margins.items()}
        diff = (x @ weights["margin"][str(w)]).item()
        choices.update(direct_margin="wide" if diff > 0 else "tight",
                       original_side=e["choices"]["side"], tight="tight", wide="wide")
        if w == REFERENCE:
            for m in FORECASTS:
                np.testing.assert_allclose(margins[m], 1000 * np.array(e["scores"][m]), rtol=0, atol=1e-9)
                assert choices[m] == e["choices"][m]
            assert choices["direct_margin"] == e["choices"]["direct_margin"]
            np.testing.assert_allclose(diff, e["direct_predictions"][1], rtol=0, atol=1e-10)
        goals[str(w)] = dict(scores_mm=margins, direct_margin_difference_mm=diff, choices=choices)
    return dict(origin=e["origin"], side_sign=e["sign"], direct_components_mm=components.tolist(),
                readable=sum(sum(s["readable"]) for s in e["samples"]), goals=goals)


def seal():
    old_choices = OUT / "sealed-choices.json"
    assert read(OUT / "rollout-receipt.json")["seal_sha256"] == sha(old_choices)
    sources = [HERE / "protocol.md", HERE / "study.py", PREVIOUS / "model.py",
               OLD / "sealed-choices.json", DEV_RESULTS, old_choices, OUT / "rollout-receipt.json",
               ROOT / "outputs/same_side_push_2026-11-24/source/choice.py"]
    weights = fit_direct()
    entries = by_origin(read(old_choices)["rows"], TEST)
    freeze(CHOICES, dict(source_hashes={str(p.relative_to(ROOT)): sha(p) for p in sources},
                         development=list(DEV), widths_mm=WIDTHS, weights=weights,
                         rows=[score_entry(e, weights) for e in entries.values()]))
    print("Sealed", len(entries), "starts at", len(WIDTHS), "widths", sha(CHOICES))


def assess(e, sealed, historical):
    i = e["origin"]
    staged = OUT / "stage/results" / f"{i}-start-0"
    paths, commands = zip(*(evaluate.verify_route(i, p, staged, e) for p in PLANS))
    np.testing.assert_array_equal(commands[0][32:], commands[1][32:])
    assert not np.array_equal(commands[0][:32], commands[1][:32])
    measurements = {}
    poses = {}
    for p, r in zip(PLANS, paths, strict=True):
        f = historical["physical"][p]
        trace = r["trace"]
        y = 1000 * trace[-1]["block"][1]
        post_hit = any(t["hit"] for t in trace)
        off = any(not t["on"] for t in trace)
        line = 1000 * (trace[-1]["min_x"] - .105)
        assert post_hit == (f["first_contact_step"] is not None) == (f["post_mm"] <= 0)
        assert off == f["off_table"]
        np.testing.assert_allclose([REFERENCE - abs(y), line], [f["final_lane_mm"], f["finish_mm"]],
                                   rtol=0, atol=1e-10)
        poses[p] = r["endpoint"]["truth"]
        measurements[p] = dict(final_y_mm=y, early_y_mm=1000 * float(np.mean(np.array(poses[p])[:, 1])),
                               post_mm=f["post_mm"], post_hit=post_hit, off_table=off, finish_mm=line,
                               otherwise_feasible=not post_hit and not off and line > 0)
    goals = {}
    for w in WIDTHS:
        success = {p: f["otherwise_feasible"] and abs(f["final_y_mm"]) < w
                   for p, f in measurements.items()}
        for p, f in historical["physical"].items():
            assert success[p] == (not f["off_table"] and f["first_contact_step"] is None and
                                  f["finish_mm"] > 0 and f["final_lane_mm"] > REFERENCE - w)
        hindsight = [narrowed_score(1000 * score(poses[p], e["initial"][2]), poses[p], w) for p in PLANS]
        choices = {**sealed["goals"][str(w)]["choices"], "true_pose": choose(hindsight)}
        if w == REFERENCE:
            assert success == historical["success"] == dict(zip(PLANS, [r["success"] for r in paths]))
            assert choices["true_pose"] == historical["choices"]["true_pose"]
        pattern = "both" if all(success.values()) else next((p for p in PLANS if success[p]), "neither")
        goals[str(w)] = dict(success=success, pattern=pattern, choices=choices, true_pose_scores_mm=hindsight)
    assert len({r["pattern"] for r in goals.values()} & set(PLANS)) <= 1
    return dict(origin=i, physical=measurements, goals=goals)


def compare(rows, method, baseline):
    switches, fixes, breaks = [], [], []
    deltas = []
    for i, goal in rows:
        new, old = (goal["choices"][k] for k in (method, baseline))
        diff = int(goal["success"][new]) - int(goal["success"][old])
        if new != old:
            switches.append(i)
        if diff:
            (fixes if diff > 0 else breaks).append(i)
        deltas.append(diff)
    # Enumerate the paired cluster bootstrap distribution by repeated convolution.
    assert tuple(i for i, _ in rows) == TEST
    pair_totals = np.array(deltas).reshape(-1, 2).sum(axis=1)
    distribution = np.array([1.])
    probabilities = np.bincount(pair_totals + 2, minlength=5) / len(pair_totals)
    for _ in pair_totals:
        distribution = np.convolve(distribution, probabilities)
    ends = np.searchsorted(distribution.cumsum(), [.025, .975]) - 2 * len(pair_totals)
    return dict(switches=switches, fixes=fixes, breaks=breaks, net=sum(deltas),
                paired_bootstrap95_percentage_points=(100 * ends / len(rows)).tolist())


def summarize(rows, width):
    goals = [(r["origin"], r["goals"][str(width)]) for r in rows]
    patterns = Counter(g["pattern"] for _, g in goals)
    completed = {m: sum(g["success"][g["choices"][m]] for _, g in goals) for m in goals[0][1]["choices"]}
    comparisons = {f"{m}_vs_{b}": compare(goals, m, b) for m, b in (
        ("side", "symmetric"), ("side", "direct_components"), ("side", "direct_margin"),
        ("side", "original_side"), ("side", "side_command"), ("true_pose", "side"),
        ("direct_components", "original_side"))}
    return dict(patterns={p:patterns[p] for p in (*PLANS,"both","neither")},
                attainable=len(goals)-patterns["neither"], completed=completed, comparisons=comparisons,
                newly_decisive=[r["origin"] for r in rows if r["goals"]["75"]["pattern"] == "both" and
                                r["goals"][str(width)]["pattern"] in PLANS])


def grade():
    data = read(CHOICES)
    for name, digest in data["source_hashes"].items():
        assert sha(ROOT / name) == digest, name
    bank = by_origin(read(OUT / "sealed-choices.json")["rows"], TEST)
    historical = by_origin(read(PREVIOUS / "results.json")["rows"], TEST)
    sealed = by_origin(data["rows"], TEST)
    evaluate.OUT = OUT
    rows = [assess(bank[i], sealed[i], historical[i]) for i in TEST]
    summaries = {str(w): summarize(rows, w) for w in WIDTHS}
    freeze(HERE / "results.json", dict(seal_sha256=sha(CHOICES), previous_results_sha256=sha(PREVIOUS / "results.json"),
                                      summary=summaries, rows=rows))
    for w, result in summaries.items():
        print(w, result["patterns"], result["completed"], "attainable", result["attainable"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("seal", "grade"))
    args = parser.parse_args()
    (seal if args.phase == "seal" else grade)()
