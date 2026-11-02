# Current state — 2 November 2026

## User objective and boundaries

The active research question is **what makes an improvement in world-model prediction translate into better physical decisions, and when does that transfer break down?** The user promoted this broader question, supplied a Consensus synthesis, and requested verified gaps, conceptual experiments and cheap checks in goal-pursuit mode. Do not assume accuracy is the sole bottleneck or invent a method before understanding the problem.

Keep the six-month, simulation-first ambition and later Panda validation. No policy training, large robotics-stack implementation or GPU run is allocated. Source projects remain intact and inactive; PandaSim may be read for context. No six-month project or new method is selected.

## Current deliverable

The [experiment program](../../../literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md), [primary-source audit](../../../literature/CONSENSUS_CLAIM_AUDIT_2026-11-02.md) and [dedicated critique](../../../literature/PREDICTION_DECISION_EXPERIMENT_CRITIC_2026-11-02.md) replace the earlier assumption that the broader question had not been literature-qualified. The audit is bounded and establishes substantial prior overlap, not an exhaustive novelty claim.

**Recommended entry:** on matched candidate actions, compare predicted versus realized future evidence, crossed with controlled evaluators, to distinguish forecast limitations from a scorer that cannot use the evidence. Min already supplies the predicted/realized substitution logic; a recent generative-WAM study explicitly lacked the matched realized images needed for this attribution. The value would come from resolving that physical question and confirming an attainable improvement, not from calling the protocol new.

The six conceptual experiments cover that attribution, errors that change the winning action, adaptive search, forecast/execution consistency, partial observation/uncertainty, and prospective forecasting of a real model improvement's control gain. Only the first two share the initial proposed data bank; the rest are conditional follow-ups. Prospective help/hurt diagnosis has prior attempts, including a separately reported failure. No unattempted-question claim.

Important corrections: ATM's 98.81% ranks model/checkpoint pairs separated by more than five success points; it is not action-choice accuracy. Planning Limits' positive VLA selection uses demonstration subgoals and simulator-state inputs. Candidate count, horizon, query dependence and searcher/selector crosses are already studied.

## Executed cheap checks

[Exact CPU constructions](../../../diagnostics/prediction_decision_logic/README.md) use Python standard library only. In a fixed 100-action example, outcome accuracy, Brier and AUC all improve while top-choice success changes from 1 to 0. Exact subset formulas show candidate-count interaction and pass exhaustive verification on a smaller case. Monotone score and continuation-mismatch controls also pass. These test measurement logic, not learned-WAM behavior or novelty. Source/result hashes are saved.

The earlier positive JEPA/DINO supplied-candidate pusher artifact was read and hashed, without inference or simulation. Both 36/36 outcomes remain positive. This panel supplies no before/after improvement labels or selection headroom. Never compare absolute latent MSE across its different encoders or modify goals to rescue a failed premise.

## Next collaborative step

Review Experiment 1's information, outcome, evaluator and execution contract, then decide whether to qualify a compatible WAM and matched branch bank. PandaSim has useful VLA/evaluation infrastructure but no inspected compatible WAM or qualified arbitrary mid-episode branch restore. Its documented scene/noise matching does not mean bit-identical RGB or full-state branching. No new robotics run should be inferred from the plan alone.

Goal tracking now works: `get_goal` returned no existing goal and a new explicitly requested, bounded research/experiment-design goal was created. The earlier root handoffs' paused-tracker limitation is historical. This bounded deliverable is complete, including the fully read final critic review, its incorporated corrections, independent arithmetic checks and local link validation. Completion concerns the experiment program and cheap checks; it does not mean the fundamental question is solved or a six-month project is selected.

## Preserved context

PPO remains [shelved](/home/nir-sassy/SAIL/Robot-Research-Directions/shelved/projected_action/README.md); its learning trial never started. C1 and all prior method closures remain scoped as recorded, with no automatic revival. The conditional-score CPU experiment failed its baseline gate. [Exemplar calibration](../../../literature/EXEMPLAR_CALIBRATION_2026-11-02.md) preserves FlashWAM, QuantWAM, geometric MotionVLA2606.08288 and Mem-World. [Lab context](docs/ASSETS_AND_ACCESS.md) distinguishes documented simulation assets from unqualified physical sensors/control and compute availability. PandaSim and VLA-Rule-Transfer stay read-only/inactive; no credentials here.
