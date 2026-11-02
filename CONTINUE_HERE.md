# Continue this investigation

Read AGENTS.md, README.md and CURRENT_STATE.md, then [COSMOS_FORECAST_CONTRACT.md](docs/COSMOS_FORECAST_CONTRACT.md), [STACK_DECISION.md](docs/STACK_DECISION.md), [IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) and the [experiment program](literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md). The [claim audit](literature/CONSENSUS_CLAIM_AUDIT_2026-11-02.md) and [scientific critique](literature/PREDICTION_DECISION_EXPERIMENT_CRITIC_2026-11-02.md) preserve prior overlap.

## Latest work completed

The user resumed work in this project and requested the documented next step. Pinned source now establishes nominal 32-row prediction, 16-action default execution, pre-action stored observations and a target clamped to the final stored row. The complete note records the exact boundary cases and limitations. Do not repeat this source investigation from scratch or call source inspection an actual checkpoint/data reproduction.

A small standalone [CPU contract prototype](diagnostics/candidate_contract/README.md) and synthetic fixture are implemented. 13 tests pass, including negative controls for changed conditioning/state, swapped pairs, partial action chunks, outcome fields, split leakage and observation-time mismatch. These verify draft bookkeeping only. No model, simulator, GPU or training run occurred.

## Next action

Resolve immutable checkpoint/statistics/embedding metadata and finish the exact controller/snapshot inventory from source. In plain words: establish which released model assets are needed and which persistent state must be restored so each candidate starts from the same situation. Model revision/license/access, actual controller composition, cached observations, random generators and rendering lifecycle remain unqualified. GPU work remains deferred.

A later collector must retain full 32-action samples before truncation. A 16-action prefix followed by a new policy does not realize the original full-chunk forecast even if the final observation has the same step number. Retain early-ended and setup-invalid records; missing nominal-horizon images are not failures. Report eligibility and outcome accounting for all states. The flat MuJoCo state API alone omits controller/gripper state.

Keep the native Cosmos/RoboCasa foundation. No PandaSim migration or scratch stack is needed now. The question remains problem-first; useful attribution can justify brainstorming without a ready method. E3–E6 are conditional, not allocated. Preserve the positive 36/36 JEPA/DINO evidence and all scoped method rejections. No new autonomous research goal is implied by these files.
