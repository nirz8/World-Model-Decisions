"""Explain the saved 5013 choice by substituting measured quantities in its scorer."""
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
SIDEWAYS = HERE.with_name("contact_sideways_2026-11-26")
sys.path.insert(0, str(SIDEWAYS))
from choices import study, substitute

METHODS = {k: study.LIVE[k] for k in ("forecast_contact", "direct_contact")}
GOALS = {"inner": 60, "outer": 70}


def counterfactuals(forecasts, actual):
    # Split the lateral errors independently within each paired forecast sample.
    error = actual[:, 2] - forecasts[:, :, 2]
    shared = error.mean(axis=1, keepdims=True)
    midpoint = forecasts.copy()
    midpoint[:, :, 2] += shared
    difference = forecasts.copy()
    difference[:, :, 2] += error - shared
    lateral = forecasts.copy()
    lateral[:, :, 2] = actual[:, 2]
    clearances = forecasts.copy()
    clearances[:, :, :2] = actual[:, :2]
    np.testing.assert_allclose(midpoint[:, :, 2].mean(axis=1), actual[:, 2].mean())
    np.testing.assert_allclose(np.diff(difference[:, :, 2], axis=1), actual[1, 2] - actual[0, 2])
    return {
        "original": forecasts,
        "actual_midpoint": midpoint,
        "actual_difference": difference,
        "actual_lateral": lateral,
        "actual_clearances": clearances,
        "all_actual": np.broadcast_to(actual, forecasts.shape),
    }


def recorded_routes(origin, expected):
    actual, _ = study.physical(origin, exact=False)
    paths = {}
    for idx, plan in enumerate(study.PLANS):
        trace = study.read(study.path_for(origin, plan, False) / "result.json")["trace"]
        assert [s["t"] for s in trace] == list(range(1, 97))
        sign = 1 if origin % 2 else -1
        paths[plan] = {t: sign * 1000 * trace[t-1]["block"][1] for t in (16, 32, 48, 64, 80, 96)}
        np.testing.assert_allclose(paths[plan][96], actual[idx, 2])
        valid = all(s["on"] and not s["hit"] for s in trace) and trace[-1]["min_x"] > .105
        for goal, centre in GOALS.items():
            assert (valid and abs(paths[plan][96] - centre) < 5) == expected[goal]["success"][plan]
    np.testing.assert_allclose(paths["tight"][16], paths["wide"][16], atol=1e-10, rtol=0)
    return actual, paths


def summarize(rows):
    summary = {}
    for method in METHODS:
        variants = rows[0]["results"][method]
        summary[method] = {}
        for variant in variants:
            total = 0
            fixes, losses, switches = [], [], []
            for row in rows:
                for goal in GOALS:
                    decisions = row["results"][method]
                    before = decisions["original"][goal]["choice"]
                    after = decisions[variant][goal]["choice"]
                    success = row["success"][goal]
                    total += int(success[after])
                    if after != before:
                        switches.append([row["origin"], goal])
                    if success[after] != success[before]:
                        (fixes if success[after] else losses).append([row["origin"], goal])
            summary[method][variant] = dict(completed=total, fixes=fixes, losses=losses, switches=switches)
    return summary


def main():
    prior_path = SIDEWAYS / "choice-results.json"
    prior = study.read(prior_path)
    seal = study.read(study.SEAL)
    assert prior["contact_seal"] == study.sha(study.SEAL)
    archive = study.archive_rows()
    design = study.read(study.SHIFT / "development.json")
    for name, digest in {**seal["sources"], **seal["dev_input_hashes"]}.items():
        assert study.sha(study.ROOT / name) == digest, name
    train, test = (
        [study.read_case(i, archive[i], design) for i in ids] for ids in (study.DEV, study.TEST)
    )
    for case in test:
        original = seal["test"][str(case["origin"])]
        for name in ("input_hashes", "external_hashes"):
            assert case[name] == original[name]
    z_train, z_test, norm = study.standardized([substitute(r) for r in train], [substitute(r) for r in test])
    assert norm == prior["physical_normalization"]
    training_targets = np.stack([study.physical(i, False)[0] for i in study.DEV])
    predictions, _ = study.fit_apply(METHODS, train, test, training_targets, z_train, z_test)

    rows = []
    example = {}
    for r, pred, saved in zip(test, predictions, prior["live"]["rows"], strict=True):
        origin = r["origin"]
        assert origin == saved["origin"]
        actual, paths = recorded_routes(origin, saved["goals"])
        success = {goal: data["success"] for goal, data in saved["goals"].items()}
        results = {}
        for method, values in pred.items():
            variants = counterfactuals(values, actual)
            results[method] = {name: {} for name in variants}
            for goal, data in study.choices(variants).items():
                original = saved["goals"][goal]["variants"]["matched"]
                np.testing.assert_allclose(data["scores_mm"]["original"], original["scores_mm"][method],
                                           atol=1e-9, rtol=0)
                assert data["choices"]["original"] == original["choices"][method]
                for variant in variants:
                    results[method][variant][goal] = dict(
                        scores_mm=data["scores_mm"][variant], choice=data["choices"][variant])
        if origin == 5013:
            example = dict(component_order=["post_clearance_mm", "finish_line_margin_mm", "final_sideways_mm"],
                           plan_order=list(study.PLANS), forecast_sample_seeds=list(study.SEEDS),
                           original_components={m: a.tolist() for m, a in pred.items()},
                           step48_image_readout_y_mm=r["anchors"]["16"][:, :, 2].tolist(),
                           actual_components=actual.tolist(), actual_sideways_path_mm=paths,
                           results=results, success=success)
        rows.append(dict(origin=origin, success=success, results=results))
    attainable = sum(any(s.values()) for r in rows for s in r["success"].values())
    assert attainable == prior["live"]["attainable"]
    output = dict(protocol_sha=study.sha(HERE / "protocol.md"), prior_sha=study.sha(prior_path),
                  example=example, attainable=attainable, summary=summarize(rows), rows=rows)
    study.freeze(HERE / "results.json", output)


if __name__ == "__main__":
    main()
