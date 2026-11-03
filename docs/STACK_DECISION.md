# Foundation for the first world model decision experiment

**3 November 2026 update:** the user authorized modular Docker integration and GPU qualification. The earlier deferral statements below describe the 2 November handoff and are superseded for this bounded engineering stage. See [current architecture](ARCHITECTURE.md), [new source/asset audit](RUNTIME_SOURCE_AUDIT_2026-11-03.md), [next runtime stage](NEXT_RUNTIME_STAGE.md) and the root current state. Policy training and large experiment campaigns remain outside this allocation.

Decision, 2 November 2026: **qualify the released Cosmos Policy model in its compatible RoboCasa environment, then implement a small experiment harness around it.** Do not build a simulator/model stack from scratch or migrate PandaSim first. No installation, clone, model download or live run is part of this documentation handoff.

## Comparison

| Option | Fit to the first experiment | Decision |
|---|---|---|
| New simulator and model stack | Gives control, but adds unvalidated dynamics, rendering, actions and model competence before answering the question | Reject as the starting foundation |
| PandaSim first | Existing policies, ROS execution, traces and outcome infrastructure; no inspected compatible action-conditioned WAM or qualified arbitrary branch restore | Retain for later Panda validation; no runtime migration now |
| Official Cosmos Policy + compatible RoboCasa | Released checkpoint, paired action/future/value outputs, native environment and a directly relevant published setting | Select for source-level preparation, with runtime qualification still required |
| Beyond Visual Quality release | Small pairing/scoring library; explicitly lacks its private experiment infrastructure and real-GPU validation | Reference implementation, not the full foundation |
| Existing JEPA/DINO pusher setup | Useful positive control and earlier local qualification; different latent-model question from the first visual-evidence attribution test | Preserve evidence; do not search harder goals to create a failure |

The first experiment needs competent frozen proposals and their predicted visual consequences. A matched pretrained model/environment avoids making new-domain model adaptation a prerequisite. This is a feasibility judgment, not a claim that Cosmos is universally best or that its checkpoint already supplies useful selection headroom.

## What the official source supplies

The [Cosmos README](https://github.com/NVlabs/cosmos-policy/blob/18a2accadf4e7a3531e56754102af5a24d2316da/README.md) exposes actions, future proprioception/images and predicted value. The [RoboCasa recipe](https://github.com/NVlabs/cosmos-policy/blob/18a2accadf4e7a3531e56754102af5a24d2316da/ROBOCASA.md) supplies a pretrained checkpoint and names the compatible RoboCasa fork. Training-data download is optional for pretrained evaluation. Repository revisions are pinned in [UPSTREAM_SOURCES.json](UPSTREAM_SOURCES.json); model revision, exact runtime lock and local compatibility remain unresolved.

The [evaluation source](https://github.com/NVlabs/cosmos-policy/blob/18a2accadf4e7a3531e56754102af5a24d2316da/cosmos_policy/experiments/robot/robocasa/run_robocasa_eval.py) prepares two external camera views, one wrist view and proprioception. It handles seven manipulation action coordinates, appending mobile-base controls when the environment expects twelve. It preserves paired action/future/value returns. The official recipe predicts 32 actions and executes 16 before querying again. Decoded camera slots are not a temporal video. The subsequent [source audit](COSMOS_FORECAST_CONTRACT.md) resolves the nominal 32-row target and end-of-episode clamping. Actual checkpoint/data consistency remains unverified.

The official README reports 8.9 GB for RoboCasa base-policy inference. Its 10 GB planning figure concerns serial ALOHA planning, not a measured budget for our candidate-bank path. These are upstream claims, not local measurements. Cached serial candidates may avoid parallel model copies, but actual memory, renderer coexistence and throughput need measurement once GPU work is resumed. No full-policy training is needed for the first attribution experiment; scorer fitting would be a separately specified later step.

The inspected [pyproject](https://github.com/NVlabs/cosmos-policy/blob/18a2accadf4e7a3531e56754102af5a24d2316da/pyproject.toml) pins RoboCasa dependencies to robosuite 1.5.1 and MuJoCo 3.2.6. Follow this recipe rather than the fork README's generic instruction to use a moving robosuite branch. The [minimal Yuan release](https://github.com/YuanJianhao508/Beyond-Visual-Quality) explicitly does not execute actions or collect oracle outcomes; its adapter is source-checked but not GPU-qualified by that release.

## New close prior and qualification consequence

[Liu et al., 2610.41970v1, 30 October 2026](https://arxiv.org/html/2610.41970v1), audits Cosmos/RoboCasa selection under repeated snapshot replay. Its episode-level interval leaves oracle improvement unresolved; observed candidate differences are not automatically reproducible opportunities. It also reports a hard-reset OpenGL-context failure that corrupts rendered observations in its tested stack. Direct-policy and planning-path exposure differ. These are configuration-specific author results, not our reproduction or a universal planning failure.

Read abstract, selected main §§3–4 and6, including continuation and repeatability details. No full appendices, raw data or code audit. The paper claims released scripts/detector/fix, but no usable release URL was established in the inspected page and two bounded searches. Do not claim its fix is available or already applied. Its contribution overlaps generic selection-opportunity and integrity audits; our residual target remains predicted-versus-realized evidence attribution, whose value depends on qualifying the measurement first.

## What our harness must add

Keep simulator/model code upstream and versioned. Own only the research-specific orchestration and records:

- Capture and restore a branch boundary including simulator, controller, wrapper/episode and random-stream state, or prove an alternative replay procedure matches the required boundary.
- Generate a shared candidate bank without stepping the environment. Preserve action/future/seed pairing and original preprocessing.
- Execute every candidate with one frozen continuation contract, retaining matched realized images, actual commands, episode outcomes and invalid attempts.
- Audit rendering before and after restoration and after model inference. Ordinary frame hashes cannot by themselves establish a healthy render of a stationary scene.
- Separate deployable scorer inputs from privileged outcomes; evaluate existing/shared stronger scorers and a direct history-and-action baseline with matched data budgets.
- Estimate repeatable candidate opportunity and clustered uncertainty; do not select an oracle from one noisy repeat and evaluate it on the same repeat as though it were deployable.

These remain planned runtime components. The [CPU record prototype](../diagnostics/candidate_contract/README.md) implements bookkeeping checks with a fake backend only. The complete evidence schema and sequence are in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).

## Conditions that change the decision

If checkpoint access or exact inference compatibility fails, first assess the official Cosmos/LIBERO path with its own compatible checkpoint; treat benchmark change as a new declared scope. Do not silently switch to an untrained Panda model. If the chosen RoboCasa panel has no reproducible opportunity, retain that positive/limited-opportunity result and reassess the research slice before expanding tasks. If restore/render integrity cannot be qualified within a bounded engineering effort, stop collecting evidence and compare another existing model/environment pair. Panda migration is justified only by a concrete later Panda experiment, not by availability of the source code.
