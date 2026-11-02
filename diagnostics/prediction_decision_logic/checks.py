"""Exact, constructed decision checks. No learned model or robotics experiment.

Run from any directory with Python 3; stdlib only. Outcomes are deterministic
unless stated. All examples are fixed constructions, not sampled populations.
"""
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import hashlib
import json
import math
import sys


def brier(labels, scores):
    return sum((p - y) ** 2 for y, p in zip(labels, scores)) / len(labels)


def auc(labels, scores):
    positives = [p for y, p in zip(labels, scores) if y]
    negatives = [p for y, p in zip(labels, scores) if not y]
    return sum((p > n) + 0.5 * (p == n) for p in positives for n in negatives) / (len(positives) * len(negatives))


def selected_success(labels, scores):
    best = max(scores)
    ties = [y for y, p in zip(labels, scores) if p == best]
    return sum(ties) / len(ties)  # uniform tie breaking


def metrics(labels, scores):
    return {
        "classification_accuracy": sum((p >= 0.5) == bool(y) for y, p in zip(labels, scores)) / len(labels),
        "brier": brier(labels, scores),
        "success_failure_auc": auc(labels, scores),
        "selected_success": selected_success(labels, scores),
    }


def choose_ratio(k, n, total):
    return Fraction(math.comb(k, n), math.comb(total, n)) if n <= k else Fraction(0)


def main():
    # 100 fixed feasible actions from ONE constructed state, 50 successes.
    # A misses nine successful actions, but still ranks 41 successes highest.
    # B fixes those errors but puts one failing action above every success.
    labels = [1] * 50 + [0] * 50
    a = [0.1] * 9 + [0.9] * 41 + [0.1] * 50
    b = [0.9] * 50 + [0.99] + [0.1] * 49
    ma, mb = metrics(labels, a), metrics(labels, b)
    assert mb["classification_accuracy"] > ma["classification_accuracy"]
    assert mb["brier"] < ma["brier"] and mb["success_failure_auc"] > ma["success_failure_auc"]
    assert ma["selected_success"] == 1 and mb["selected_success"] == 0

    # Exact expectation over uniform N-action subsets, sampled without replacement.
    # A has 41 top-scored successes. Conditional on missing those, its 59 ties
    # contain nine successes. B fails whenever its single false-positive is in
    # the set, or when the set contains only the 49 other failures.
    sweep = []
    for n in [1, 2, 4, 8, 16, 32, 64, 100]:
        sa = 1 - choose_ratio(59, n, 100) * Fraction(50, 59)
        sb = 1 - Fraction(n, 100) - choose_ratio(49, n, 100)
        oracle = 1 - choose_ratio(50, n, 100)
        assert 0 <= sa <= oracle and 0 <= sb <= oracle
        sweep.append({"N": n, "A_success": float(sa), "B_success": float(sb), "candidate_oracle_coverage": float(oracle)})

    # Independently verify the subset formula by exhaustive enumeration on a
    # smaller version: three successes, three failures; A misses one success.
    small_labels = [1, 1, 1, 0, 0, 0]
    small_a = [0.1, 0.9, 0.9, 0.1, 0.1, 0.1]
    small_b = [0.9, 0.9, 0.9, 0.99, 0.1, 0.1]
    max_formula_error = 0.0
    for n in range(1, 7):
        subsets = list(combinations(range(6), n))
        for scores, expected in [
            (small_a, 1 - choose_ratio(4, n, 6) * Fraction(3, 4)),
            (small_b, 1 - Fraction(n, 6) - choose_ratio(2, n, 6)),
        ]:
            actual = sum(selected_success([small_labels[i] for i in ids], [scores[i] for i in ids]) for ids in subsets) / len(subsets)
            max_formula_error = max(max_formula_error, abs(actual - float(expected)))
    assert max_formula_error < 1e-12

    # Strictly increasing score sharpening changes Brier score but preserves
    # order. This tests an argmax-only selector, not threshold/risk-aware control.
    sharpened = [p * p / (p * p + (1 - p) ** 2) for p in b]
    m_sharp = metrics(labels, sharpened)
    assert m_sharp["brier"] < mb["brier"]
    assert m_sharp["selected_success"] == mb["selected_success"]
    assert m_sharp["success_failure_auc"] == mb["success_failure_auc"]

    # Forecast target mismatch: hypothetical full-plan outcome versus the actual
    # prefix followed by a DIFFERENT, fixed continuation. These tables are the
    # constructed environment definition; there is no model-learning claim.
    full_plan = [1, 0]
    executed_continuation = [0, 1]
    old_scores, improved_plan_scores = [0.4, 0.6], [1.0, 0.0]
    continuation = {
        "full_plan_labels": full_plan,
        "actual_continuation_labels": executed_continuation,
        "old_full_plan_brier": brier(full_plan, old_scores),
        "new_full_plan_brier": brier(full_plan, improved_plan_scores),
        "old_executed_success": selected_success(executed_continuation, old_scores),
        "new_executed_success": selected_success(executed_continuation, improved_plan_scores),
        "matched_continuation_oracle_success": selected_success(executed_continuation, executed_continuation),
    }
    assert continuation["old_executed_success"] == 1 and continuation["new_executed_success"] == 0

    # Re-read the preserved positive robot-simulator artifact. No rerun, new
    # candidate, harder goal, new model inference, or score comparison across
    # encoders. This check prevents an experiment plan from inventing headroom.
    root = Path(__file__).resolve().parents[2]
    source = root / "diagnostics/baseline_qualification/jepa_wms/contact_comparison_v3_2026-11-01.json"
    existing = json.loads(source.read_text())
    preserved = {
        "source": str(source.relative_to(root)),
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "scope": existing["scope"],
        "models": {name: model["descriptive_choice_success"] for name, model in existing["models"].items()},
        "interpretation": "Positive saturated supplied-candidate check; no before/after learned improvement and no control-gain signs to infer.",
    }
    result = {
        "scope": "Exact constructed decision examples and read-only artifact inspection; not WM, policy, simulation or hardware evidence.",
        "python": sys.version.split()[0],
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "outcome_prediction_counterexample": {"A": ma, "B": mb, "candidate_count": 100},
        "candidate_count_sweep_exact": sweep,
        "subset_formula_exhaustive_max_error": max_formula_error,
        "monotone_score_change": {"before": mb, "after": m_sharp},
        "continuation_contract_counterexample": continuation,
        "preserved_positive_baseline": preserved,
        "new_model_inference": 0,
        "new_simulator_runs": 0,
        "training_runs": 0,
        "gpu_runs": 0,
    }
    output = Path(__file__).with_name("results.json")
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ["preserved_positive_baseline"]}, indent=2))
    print("Preserved baseline inspected; full result:", output)


if __name__ == "__main__":
    main()
