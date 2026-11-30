"""Seal shifted-target predictions, then compare with both executed pushes."""
import argparse
from itertools import product
from pathlib import Path

import numpy as np

from development import (HERE, ROOT, PREVIOUS, TARGET_NAMES, PLANS, SELECTED, array_choice,
                         ceilings, features, freeze, read, reversals, sha, terminal_margin)
from model import OUT, SEEDS, score
import evaluate

TEST = tuple(range(4900, 4916))
BASES = ("raw", "symmetric", "side", "side_command")
SEALED = HERE / "choices.json"


def early_geometry(marks, post, sign):
    marks = np.asarray(marks)
    y = np.mean(marks[:, 1])
    # Recenter both objects together to remove the painted lane from the geometric
    # score. The remaining 75 mm cap exceeds every shifted target's best margin.
    translation = [0., y]
    clearance = 1000 * score(marks - translation, np.asarray(post) - translation)
    return np.array([clearance, 1000 * sign * y])


def margins(geometry, centre, width, drift=0):
    return np.minimum(geometry[..., 0], width - abs(geometry[..., 1] + drift - centre))


def forecast_case(entry, design):
    assert [s["seed"] for s in entry["samples"]] == list(SEEDS)
    x = features(entry, True)
    weights = design["weights"]
    direct = (x @ weights["components"]).reshape(2, 3)
    drift = x @ weights["drift"]
    post, sign = entry["initial"][2], entry["sign"]
    pairs = {}
    predicted_y = {}
    for m in BASES:
        geometry = np.array([[early_geometry(p, post, sign) for p in s["poses"][m]] for s in entry["samples"]])
        saved = np.array([s["scores"][m] for s in entry["samples"]]) * 1000
        np.testing.assert_allclose(margins(geometry, 0, 75), saved, rtol=0, atol=1e-9)
        assert array_choice(saved.mean(axis=0)) == entry["choices"][m]
        pairs[m] = geometry
        y = geometry[..., 1].mean(axis=0)
        predicted_y[m] = y.tolist()
        predicted_y[m+"_tail"] = (y+drift).tolist()
    predicted_y["direct_components"] = direct[:, 2].tolist()
    goals = {}
    target = design["selected"]
    for g, c in zip(TARGET_NAMES, target["centres"], strict=True):
        w = target["half_width"]
        scores = {}
        for m, geometry in pairs.items():
            scores[m] = margins(geometry, c, w).mean(axis=0).tolist()
            scores[m+"_tail"] = margins(geometry, c, w, drift).mean(axis=0).tolist()
        scores["direct_components"] = terminal_margin(direct, c, w).tolist()
        choices = {m:array_choice(values) for m, values in scores.items()}
        diff = (x @ weights["direct"][g]).item()
        choices.update(direct_margin="wide" if diff > 0 else "tight", goal_lookup=design["goal_lookup"][g],
                       original=entry["choices"]["side"], tight="tight", wide="wide")
        goals[g] = dict(scores_mm=scores, choices=choices, direct_margin_difference_mm=diff)
    return dict(origin=entry["origin"], sign=sign, post=post, goals=goals, drift_mm=drift.tolist(),
                predicted_y_mm=predicted_y, readable=sum(sum(s["readable"]) for s in entry["samples"]))


def seal():
    design = read(SELECTED)
    for n,h in design["sources"].items():
        assert sha(ROOT / n) == h
    archive = OUT / "sealed-choices.json"
    receipt = OUT / "rollout-receipt.json"
    assert read(receipt)["seal_sha256"] == sha(archive)
    rows = read(archive)["rows"]
    assert tuple(r["origin"] for r in rows) == TEST
    files = [SELECTED, archive, receipt, HERE / "study.py", HERE / "protocol.md",
             Path(evaluate.__file__), ROOT / "outputs/same_side_push_2026-11-24/source/choice.py"]
    freeze(SEALED, dict(sources={str(p.relative_to(ROOT)):sha(p) for p in files}, selected=design["selected"],
                        rows=[forecast_case(r, design) for r in rows]))
    print("Sealed", sha(SEALED))


def observed_case(entry, prepared, earlier, target):
    i = entry["origin"]
    assert i == prepared["origin"] == earlier["origin"]
    staged = OUT / "stage/results" / f"{i}-start-0"
    records, cmds = zip(*(evaluate.verify_route(i, p, staged, entry) for p in PLANS))
    np.testing.assert_array_equal(cmds[0][32:], cmds[1][32:])
    assert not np.array_equal(cmds[0][:32], cmds[1][:32])
    true_early, terminal = [], []
    for p, r in zip(PLANS, records, strict=True):
        f = earlier["physical"][p]
        assert (f["post_mm"] <= 0) == any(t["hit"] for t in r["trace"])
        assert not f["off_table"] and all(t["on"] for t in r["trace"])
        last = r["trace"][-1]
        y = prepared["sign"] * 1000 * last["block"][1]
        np.testing.assert_allclose([75-abs(y), 1000*(last["min_x"]-.105)],
                                   [f["final_lane_mm"], f["finish_mm"]], atol=1e-9, rtol=0)
        terminal.append([f["post_mm"], f["finish_mm"], y])
        true_early.append(early_geometry(r["endpoint"]["truth"], prepared["post"], prepared["sign"]))
    true_early, terminal = np.array(true_early), np.array(terminal)
    observed_clearance = terminal[:, :2].min(axis=1)
    goals = {}
    window_checks = []
    for g,c in zip(TARGET_NAMES, target["centres"], strict=True):
        w = target["half_width"]
        # Compute the native binary grade independently of the clearance score.
        ok = {p:(all(t["on"] and not t["hit"] for t in r["trace"]) and r["trace"][-1]["min_x"] > .105 and
                 abs(prepared["sign"]*r["trace"][-1]["block"][1] - c/1000) < w/1000)
              for p,r in zip(PLANS, records, strict=True)}
        full = terminal_margin(terminal, c, w)
        np.testing.assert_array_equal(full > 0, [ok[p] for p in PLANS])
        hindsight = dict(true_early=margins(true_early, c, w),
                         true_early_tail=margins(true_early, c, w, prepared["drift_mm"]),
                         true_final_y=np.minimum(true_early[:,0], w-abs(terminal[:,2]-c)),
                         true_clearance=np.minimum(observed_clearance, w-abs(true_early[:,1]-c)),
                         true_both=full)
        choices = {**prepared["goals"][g]["choices"], **{m:array_choice(sc) for m,sc in hindsight.items()}}
        assert ok[choices["true_both"]] == any(ok.values())
        goals[g] = dict(success=ok, choices=choices, hindsight_mm={m:sc.tolist() for m,sc in hindsight.items()})
        window_checks.append([terminal_margin(terminal,c,w+d)>0 for d in (-1,0,1)])
    vary = np.array(window_checks)
    original = vary[:,1,:]
    reverse = bool(reversals(original[None,...])[0])
    robust = reverse and all(np.array_equal(vary[[0,1], [a,b], :], original) for a,b in product((0,2), repeat=2))
    predictions = {m:np.asarray(v) for m,v in prepared["predicted_y_mm"].items()}
    predictions["true_early"] = true_early[:,1]
    predictions["true_early_tail"] = true_early[:,1]+prepared["drift_mm"]
    return dict(origin=i, goals=goals, reversal=reverse, robust_reversal=robust,
                early_geometry_mm=true_early.tolist(), actual_components_mm=terminal.tolist(),
                y_absolute_error_mm={m:abs(v-terminal[:,2]).tolist() for m,v in predictions.items()})


def utility(goal, method):
    return int(goal["success"][goal["choices"][method]])


def compare(rows, first, second):
    switches, fixes, breaks = [], [], []
    gains = []
    for r in rows:
        gain = 0
        for name, g in r["goals"].items():
            case = [r["origin"], name]
            if g["choices"][first] != g["choices"][second]:
                switches.append(case)
            diff = utility(g, first) - utility(g, second)
            if diff:
                (fixes if diff > 0 else breaks).append(case)
            gain += diff
        gains.append(gain)
    # Exact empirical cluster bootstrap, retaining both origins and both goals per geometry.
    counts = np.array(gains).reshape(-1, 2).sum(axis=1)
    probability = np.bincount(counts + 4, minlength=9) / len(counts)
    distribution = [1.]
    for _ in counts:
        distribution = np.convolve(distribution, probability)
    ci = (np.searchsorted(np.cumsum(distribution), [.025, .975]) - 4*len(counts)) * 100 / (2*len(rows))
    return dict(switches=switches, fixes=fixes, breaks=breaks, net=sum(gains), bootstrap95_pp=ci.tolist())


def summarize(rows):
    ok = np.array([[[r["goals"][g]["success"][p] for p in PLANS] for g in TARGET_NAMES] for r in rows])
    stats = {}
    for m in rows[0]["goals"]["inner"]["choices"]:
        per_goal = {g:sum(utility(r["goals"][g],m) for r in rows) for g in TARGET_NAMES}
        flips = [r["origin"] for r in rows if r["goals"]["inner"]["choices"][m] != r["goals"]["outer"]["choices"][m]]
        both_right = [r["origin"] for r in rows if r["reversal"] and all(utility(g,m) for g in r["goals"].values())]
        stats[m] = dict(per_goal=per_goal, completed=sum(per_goal.values()), choices_change=flips,
                        both_correct_on_reversals=both_right)
    pairs = [("side","symmetric"), ("side","direct_components"), ("side","direct_margin"), ("side","original"),
             ("side","goal_lookup"), ("side","side_command"), ("side_tail","side"), ("symmetric_tail","symmetric"),
             ("side_tail","symmetric_tail"), ("side_tail","direct_components"), ("side_tail","direct_margin"),
             ("side_tail","side_command_tail"), ("true_early","side"), ("true_early_tail","true_early"),
             ("true_final_y","true_early"), ("true_clearance","true_early"), ("true_both","true_early")]
    return dict(ceilings=ceilings(ok), by_goal={g:dict(only_tight=int((ok[:,j,0]&~ok[:,j,1]).sum()),
                only_wide=int((ok[:,j,1]&~ok[:,j,0]).sum()), both=int(ok[:,j].all(axis=1).sum()),
                neither=int((~ok[:,j].any(axis=1)).sum())) for j,g in enumerate(TARGET_NAMES)},
                reversals=[r["origin"] for r in rows if r["reversal"]],
                robust_reversals=[r["origin"] for r in rows if r["robust_reversal"]], methods=stats,
                terminal_y_mae_mm={m:float(np.mean([r["y_absolute_error_mm"][m] for r in rows]))
                                   for m in rows[0]["y_absolute_error_mm"]},
                comparisons={a+"_vs_"+b:compare(rows,a,b) for a,b in pairs})


def grade():
    sealed = read(SEALED)
    for p,h in sealed["sources"].items():
        assert sha(ROOT / p) == h
    bank = read(OUT / "sealed-choices.json")["rows"]
    historical = PREVIOUS / "results.json"
    archive = read(historical)["rows"]
    evaluate.OUT = OUT
    rows = [observed_case(e,s,a,sealed["selected"]) for e,s,a in zip(bank,sealed["rows"],archive,strict=True)]
    assert tuple(r["origin"] for r in rows) == TEST
    summary = summarize(rows)
    result_files = [OUT / "rollouts/results" / f"{i}-{p}-0/result.json" for i in TEST for p in PLANS]
    freeze(HERE/"results.json", dict(seal_sha256=sha(SEALED), source_hashes={str(p.relative_to(ROOT)):sha(p)
           for p in (historical,*result_files)}, summary=summary, rows=rows))
    print(summary["ceilings"], summary["reversals"], summary["robust_reversals"], summary["by_goal"])
    for m,s in summary["methods"].items():
        print(m, s["per_goal"], s["completed"], len(s["both_correct_on_reversals"]),
              round(summary["terminal_y_mae_mm"].get(m,0),2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("seal","grade"))
    args = parser.parse_args()
    (seal if args.phase == "seal" else grade)()
