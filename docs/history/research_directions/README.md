# Robot Research Directions

Find an original, consequential robotics method under a six-month, simulation-first scope, with later Franka Emika Panda validation.

**Current phase: deepen the user-promoted problem.** **What makes an improvement in world-model prediction translate into better physical decisions—and when does that transfer break down?** A ready method is not required. The question leaves open which prediction properties matter and how the decision procedure uses them. No six-month project or method is selected.

The [current experiment program](../../../literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md) starts with missing predictive evidence versus scorer failure. The [Consensus claim audit](../../../literature/CONSENSUS_CLAIM_AUDIT_2026-11-02.md) and [dedicated critique](../../../literature/PREDICTION_DECISION_EXPERIMENT_CRITIC_2026-11-02.md) separate existing experiments from useful extensions. Small [CPU logic checks](../../../diagnostics/prediction_decision_logic/README.md) are complete; no new robot/model experiment ran.

The completed [problem comparison](../../../literature/PROBLEM_FIRST_SHORTLIST_2026-11-02.md) and [dedicated critique](../../../literature/PROBLEM_FIRST_CRITIC_2026-11-02.md) assessed an earlier, narrower action-accuracy framing. The user broadened it to examine the link from prediction improvements to decisions. Memory and transferable learning from video remain alternatives. See the [recorded framing decision](docs/DECISIONS.md#promote-the-prediction-to-decision-question--2-november-2026).

The user’s contribution exemplars are **FlashWAM, QuantWAM, geometric MotionVLA and Mem-World**. See the [calibration note](../../../literature/EXEMPLAR_CALIBRATION_2026-11-02.md). Substantive model-specific efficiency and methods using established components remain eligible.

## Start here

1. [Current state](CURRENT_STATE.md) — latest instructions, active search and evidence limits.
2. [Research protocol](docs/RESEARCH_PROTOCOL.md) — current problem-selection criteria and historical method-development gates.
3. [Candidate register](docs/CANDIDATES.md), [decisions](docs/DECISIONS.md) and [source ledger](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/REFERENCES.md).
4. [Continue here](CONTINUE_HERE.md) — concise handoff for a new conversation.

## Project map

| Location | Contents |
|---|---|
| [docs/](/home/nir-sassy/SAIL/Robot-Research-Directions/docs/README.md) | Protocol, decisions, candidate register and lab/access context |
| [literature/](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/README.md) | Dated primary-source reading, comparisons and dedicated critiques |
| [diagnostics/](/home/nir-sassy/SAIL/Robot-Research-Directions/diagnostics/README.md) | CPU discovery checks and isolated released-model baselines; no new trained robot policy |
| [shelved/](/home/nir-sassy/SAIL/Robot-Research-Directions/shelved/README.md) | Preserved directions that are not active |
| [archive/](/home/nir-sassy/SAIL/Robot-Research-Directions/archive/README.md) | Imported historical material, prior status snapshots and reorganization provenance |

The [projected-action/PPO candidate](/home/nir-sassy/SAIL/Robot-Research-Directions/shelved/projected_action/README.md) is **shelved at the user's request**. Its notes, criticism, code, measured diagnostics and unexecuted trial plan remain available. Do not resume that trial by default.

GPU testing remains deferred. Possible RTX5090/DGX access is unqualified; local GPU size must not dictate weak baselines. The Panda's physical sensors/control/timing remain unqualified despite substantial simulation assets. Read [lab and software context](docs/ASSETS_AND_ACCESS.md).

The source projects `/home/nir-sassy/SAIL/PandaSim` and `/home/nir-sassy/SAIL/VLA-Rule-Transfer` remain intact and inactive for this task.
