# Prediction and decision logic checks

Run `python3 diagnostics/prediction_decision_logic/checks.py` from the workspace root. Python 3 standard library only; no installation, model, simulator, training or GPU.

The script computes exact constructed counterexamples for aggregate outcome metrics, candidate count, monotone score changes and execution-continuation mismatch. It independently verifies subset formulas by exhaustive enumeration on a smaller case. It also reads and hashes the existing positive pusher result without changing it. Results are saved in `results.json`, including the script hash.

These examples test measurement logic. They do not establish an empirical world-model failure, prevalence, a new algorithm, or an experiment's novelty. The [experiment plan](../../literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md) gives the real-model questions and controls.
