"""Choose targets and fit controls using only the earlier 4800-series starts."""
from itertools import combinations, product
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = HERE.with_name("side_contact_push_2026-11-25")
sys.path.insert(0, str(PREVIOUS))
from model import OLD, NEAR, PLANS, best, features, freeze, read, ridge, sha

DEV = tuple(range(4800, 4816))
TARGET_NAMES = ("inner", "outer")
SELECTED = HERE / "development.json"


def array_choice(values):
    return best(dict(zip(PLANS, values, strict=True)))


def terminal_margin(components, centre, width):
    post, line, y = np.moveaxis(components, -1, 0)
    return np.minimum(np.minimum(post, line), width - abs(y - centre))


def ceilings(ok):
    # Axes are start, goal and plan. Plans can differ between starts when the goal is ignored.
    attainable = int(ok.any(axis=2).sum())
    state_only = int(ok.sum(axis=1).max(axis=1).sum())
    goal_only = int(ok.sum(axis=0).max(axis=1).sum())
    return dict(attainable=attainable, state_only=state_only, goal_only=goal_only)


def reversals(ok):
    unique = ok.sum(axis=2) == 1
    return unique.all(axis=1) & (ok[:, 0, 0] != ok[:, 1, 0])


def load_development():
    bank = OLD / "sealed-choices.json"
    prior = NEAR / "results.json"
    starts, archive = read(bank)["rows"], read(prior)
    assert archive["seal"]["seal_sha256"] == sha(bank)
    assert tuple(e["origin"] for e in starts) == DEV
    x, actual, drifts = [], [], []
    sources = [HERE / "protocol.md", HERE / "development.py", PREVIOUS / "model.py", prior, bank]
    for i, e, label in zip(DEV, starts, archive["rows"], strict=True):
        assert i == label["origin"]
        x.append(features(e, True))
        routes, tails = [], []
        for p in PLANS:
            path = OLD / "rollouts/results" / f"{i}-{p}-0/result.json"
            sources.append(path)
            r = read(path)
            assert (r["seed"], r["side"]) == (i, p)
            f = label["physical"][p]
            assert not f["off_table"] and all(step["on"] for step in r["trace"])
            assert (f["post_mm"] > 0) == (r["first_hit"] is None)
            last = r["trace"][-1]
            y = 1000 * e["sign"] * last["block"][1]
            np.testing.assert_allclose([abs(y), 1000 * (last["min_x"] - .105)],
                                       [75-f["final_lane_mm"], f["finish_mm"]], atol=1e-10, rtol=0)
            early = 1000 * e["sign"] * np.mean(np.array(r["endpoint"]["truth"])[:, 1])
            routes.append([f["post_mm"], f["finish_mm"], y])
            tails.append(y - early)
        actual.append(routes)
        drifts.append(tails)
    return x, np.array(actual), drifts, sources


def candidate(actual, centres, width):
    def passes(c, w):
        return terminal_margin(actual, c, w) > 0
    ok = np.stack([passes(c, width) for c in centres], axis=1)
    limits = ceilings(ok)
    rev = reversals(ok)
    robust = rev.copy()
    for changes in product((-1, 1), repeat=2):
        varied = np.stack([passes(c, width+d) for c,d in zip(centres, changes)], axis=1)
        robust &= (varied == ok).all(axis=(1, 2))
    ids = np.array(DEV)
    cluster_count = len(set(ids[robust] // 2))
    gap = limits["attainable"] - limits["goal_only"]
    qualifies = robust.sum() >= 3 and cluster_count >= 2
    return dict(centres=centres, half_width=width, **limits, robust_origins=ids[robust].tolist(),
                reversal_origins=ids[rev].tolist(), robust_geometries=cluster_count,
                eligible=bool(qualifies and gap >= 2), qualifies_reversals=bool(qualifies))


def priority(c):
    room = c["attainable"] - max(c["state_only"], c["goal_only"])
    return (-room, -len(c["robust_origins"]), -c["attainable"], c["half_width"], *c["centres"])


def main():
    x, actual, drifts, sources = load_development()
    grid = [candidate(actual, centres, width) for centres in combinations(range(40, 106, 5), 2)
            if centres[1]-centres[0] >= 10 for width in (5, 10, 15)]
    eligible = [c for c in grid if c["eligible"]]
    fallback = [c for c in grid if c["qualifies_reversals"]]
    if not eligible and not fallback:
        freeze(SELECTED, dict(grid=grid, selected=None))
        print("No pair qualifies for evaluation.")
        return
    selected = (min(eligible, key=priority) if eligible else
                min(fallback, key=lambda c: (-len(c["robust_origins"]), priority(c))))
    weights = dict(components=ridge(x, actual), drift=ridge(x, drifts), direct={})
    goal_lookup = {}
    for g,c in zip(TARGET_NAMES, selected["centres"]):
        margin = terminal_margin(actual, c, selected["half_width"])
        weights["direct"][g] = ridge(x, margin[:, 1]-margin[:, 0])
        goal_lookup[g] = array_choice((margin > 0).sum(axis=0))
    freeze(SELECTED, dict(sources={str(p.relative_to(ROOT)):sha(p) for p in sources}, selected=selected,
                         grid=grid, eligible_count=len(eligible), weights=weights, goal_lookup=goal_lookup))
    print(len(grid), "pairs;", len(eligible), "eligible;", selected, goal_lookup)


if __name__ == "__main__":
    main()
