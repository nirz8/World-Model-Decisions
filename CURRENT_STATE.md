# Current state

Updated 2 November 2026. Work is now in this dedicated project. The user asked to read AGENTS.md/CONTINUE_HERE.md and execute the documented next source-inspection and CPU-contract step. No new unrestricted goal pursuit, GPU run or policy training was requested.

## Latest completed step

[Source inspection](docs/COSMOS_FORECAST_CONTRACT.md) traced the pinned RoboCasa loader, training config, observation-recording code, inference prefix and selected simulator/controller definitions. The target is `min(t + 32, T - 1)` in stored rows. Observations precede their actions; end-of-episode image clamping and action padding are distinct. Even with exactly 32 actions left, the last stored image is only 31 transitions ahead. The checkpoint and actual training dataset artifacts have not been verified against this source contract.

The default evaluator executes 16 of 32 proposed actions and keeps the original future/value. Full-chunk forecast fidelity and prefix-plus-replanning utility are different comparisons. Record early terminations and missing future images explicitly; do not derive a deployable timestamp from hindsight episode length or silently drop successful early-ended states.

The pinned robosuite flat state includes time/qpos/qvel, while controller goals/references and gripper commands also retain state. Complete arbitrary branching is still unqualified. Source defaults suggest 20 Hz and OSC delta control, but merged runtime configuration and actual device behavior remain unverified.

## Executed CPU work

A [draft candidate-record prototype](diagnostics/candidate_contract/README.md), synthetic fixture and 13 passing stdlib tests check full action/image pairing, candidate-generation invariance, scorer input separation, grouped splits, finite scores and matched observation/execution contracts. Tests include deliberately broken fake samplers and records. These are bookkeeping checks, not Cosmos inference, image data, robot performance or proof of complete simulator-state isolation. Source/code hashes and results are saved.

Imported scientific evidence is unchanged: the original metric counterexamples remain constructions, and the prior JEPA/DINO panel remains 36/36 for both. No new simulator, inference, training, GPU or hardware run. No heavyweight stack or checkpoint was installed.

## Scientific and engineering position

The problem remains what makes prediction improvements improve physical decisions. E1 missing-evidence versus evaluator attribution is first priority, with E2 on the same bank where justified. Extensive prior overlap remains; no new algorithm or paper claim is established. The October 30 audit's opportunity/rendering objections still apply.

Retain official Cosmos Policy + compatible RoboCasa as the foundation to qualify, with a small owned harness. No PandaSim runtime migration. The earlier design goal is complete; the scientific question and runtime qualification remain open.

## Next bounded step

Resolve the immutable checkpoint/statistics/text-embedding metadata and complete a source-level controller/snapshot inventory for the pinned runtime. In plain words: verify exactly which released model inputs we will use and what must be restored between candidate actions. Then implement a simulator adapter only within an explicitly allocated runtime stage; GPU deferral still stands. Full training-data and rendering integrity remain separate runtime qualifications.

Read [CONTINUE_HERE.md](CONTINUE_HERE.md), the [source contract](docs/COSMOS_FORECAST_CONTRACT.md) and [implementation plan](docs/IMPLEMENTATION_PLAN.md). Root instructions control; imported discovery/PandaSim snapshots remain historical context.
