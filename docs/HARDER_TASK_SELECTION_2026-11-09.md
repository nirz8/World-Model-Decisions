# A harder task for prediction-to-decision research

Execution update9 November: the user subsequently authorized the proposed eight episodes. [Qualification completed](../diagnostics/coffee_qualification_2026-11-09/README.md):5 successes,3 missed-grasp failures,0 unknown/invalids. Preserve the following task-selection rationale as history; it is not a pending collection request. Further same-state comparison remains unallocated.

9 November 2026. **Research and task-design proposal, not an executed experiment.** The user asks to investigate this Cosmos model's documented failures and construct a useful harder task. All earlier allocations are complete. No new inference, simulator episode, training or visual judgment was run for this investigation.

Recommend **CoffeeSetupMug**: pick a mug from the counter, place it below the coffee dispenser, and move the hand away. Study missed grasps, lost grasps and misplaced releases within this existing skill. Begin with the benchmark's normal object/pose distribution, two existing evaluation scenes and native task limits. Difficulty and useful action-choice differences remain unmeasured on our DGX profile.

## Evidence and its scope

The [Cosmos Policy paper, v1](https://arxiv.org/html/2601.16163v1) shows a base world model missing a lost bag-slider grasp (Figure 6, ALOHA). It identifies rollout-distribution coverage, limited temporal context/horizon and planning latency as limitations (§§4–6). RoboCasa already includes unsuccessful human demonstrations; its checkpoint is not trained only on successes. Direct RoboCasa evaluation executes 16 of 32 commands; the paper's planning method commits a full chunk. These are source facts, not measurements of our mug task.

An [independent user's report](https://github.com/NVlabs/cosmos-policy/issues/24#issuecomment-4396301240) gives direct-policy success of 35% for CoffeeSetupMug, 50% for PnPCounterToCab and 100% for TurnOffMicrowave, with 20 trials per task. This is a useful scouting lead, not an official per-task table, a reproduced result or proof of within-start choice opportunity. Raw logs, exact source revision and complete settings were not supplied. The comment's separately reported planning differences are not used to claim a planning effect.

Pinned source confirms task support, sampling, success and horizon. The exact native CoffeeSetupMug predicate is mug-body XY distance <4 cm from the dispenser site, absolute Z difference <10 cm, and gripper-reference distance >25 cm from the mug. It does **not** explicitly require upright orientation, stable support or a sustained hold. Do not silently add those requirements to the task score. Tilt, support, velocity and grip persistence can be separate analyst diagnostics. The official task budget is **600** actions, not the microwave's 500. A hash-verified, non-executing pickle opcode scan also confirms the canonical setup-mug instruction is already in our cached text embeddings. Actual episode instructions/fixtures still require runtime preflight.

Source versions, exact reading depth, evidence distinctions and access limitations are in the [source audit](../diagnostics/task_design_2026-11-09/source-audit.json).

## Task choice

| Candidate | Why it could answer our question | Main objection | Decision |
| --- | --- | --- | --- |
| CoffeeSetupMug | A missed grasp can produce an empty-hand future instead of a transported mug; placement gives an object-to-target relation to inspect. Native mug instances and handle orientations already vary. | Some grasps will be visually hidden; the native success predicate is coarser than a stable-placement objective. | First qualification task. |
| PnPCounterToCab | Object lifting, transport and release with distractors; an existing skill and a moderate scouting result. | Cabinet entry and final placement may be occluded; a failed task can still lack any better sampled action. | Named alternative requiring its own declared allocation, not an automatic fallback. |
| PnPCounterToMicrowave | More constrained transport and placement in an open microwave. | Interior occlusion makes a repeat of the unjudgeable-picture problem plausible. | Secondary candidate. |
| A new bag, fluid, moving-target or long recipe task | Could be difficult. | Adds unsupported skills, physics, timing or long-horizon credit assignment before establishing this checkpoint can propose useful actions. | Defer. |

The motivating hypothesis is **“the forecast depicts a mug being carried or placed even though the proposed actions miss, lose or misplace it.”** This is our hypothesis, not an observed RoboCasa failure. A rival hypothesis is that pictures contain adequate evidence but the scorer ignores grasp/support/placement. A third is that the candidate generator supplies no successful alternative. These imply different next steps.

## First proposed allocation: qualify the task

The [machine-readable proposal](../configs/proposals/coffee-qualification-2026-11-09.json) contains eight new independent episode origins: seeds210–213 in scene(1,1), seeds214–217 in scene(2,2). All are exploratory development. Use the existing frozen checkpoint/reference profile, policy seed195, five denoising steps, native cameras and object split B. Keep the native placement/rotation sampler unchanged. Do not move objects after reset, alter friction, add occluders, tighten success thresholds or shorten the episode to produce failures.

Run the ordinary **16-command feedback loop** to first native success or600 task actions, including every approach/transport command. At most38 model calls per episode,304 total; no extra candidates, branches or technical repeats. Proposed coordinator cap7200s, model phase1500s/100 calls, simulator700s; two CPU cores per worker, simulator GPU1/model GPU2, immediate idle checks and existing exclusion/ownership rules. Errors are unknown; no automatic retries, replacements or task switches. No job is launched by this document or config.

First implement task-aware instrumentation: existing contact-pilot workers are microwave-specific and cannot simply receive a different task string. Verify cached task-language coverage, fixtures/assets, legal observations and native action/control semantics before model execution. Save full32 proposals and actual commands, each legal observation, native episode outcome, and separate object/gripper/contact/placement traces. Preserve full reference state at policy boundaries in compressed analyst-only artifacts with a finite storage cap, so later replay admission need not depend on an invented arbitrary snapshot restore. None of the private fields enter model or judge inputs.

The eight episodes answer whether the checkpoint shows both competence and meaningful failure mechanisms, and whether grasp/placement can be seen. Their aggregate success rate does not answer whether a selector can help. Inspect all eight, including easy cases, failures and unknowns. Label boundary selection and any task/rubric adjustments as development; no confirmatory claim from these episodes.

## Then construct the actual choice comparison

Only after qualification, freeze a separate finite branching protocol. Choose grasp and placement boundaries using a predeclared event rule developed from the scouting trajectories, not the old microwave's fixed action240 or hindsight choice of failed branches. Retain all declared starts and unavailable boundaries. Generate several untouched model plans per common state and repeat with matched continuation streams. Freeze the exact state, source observation, action length, continuation, model random streams and unchanged terminal task utility.

Keep two questions explicit:

1. **Decision opportunity under normal feedback:** execute each candidate's16-command prefix, then identical16-step continuation to the native task limit. Check whether candidates have repeatably different eventual outcomes within the same start. A harder task with unanimous failure still cannot validate a better selector.
2. **Nominal forecast fidelity:** an original32-step future only pairs with executing those exact32 commands, subject to early-success availability. This is a separately declared full-chunk/planning arm, including a first/uniform/native-score baseline with that same execution rule. Never use a32-step observation after replanning at16 as its matching actual future, or credit a scorer for a gain caused by changing feedback length. A future-only16 predictor or a forecast of the replanning controller would need its own qualification; it is not obtained by relabelling the current image.

The second arm may be appropriate for a planning study, but success differences confined to it must be reported as full-chunk results. We have not yet chosen or allocated that branching budget. No automatic full campaign follows from the eight-episode proposal.

## Judge evidence and conditional repairs

Before asking for ratings, check actual matched views support concrete visible facts: is the mug still on the counter, visibly carried, lost, or below the dispenser? Provide the same current views, allowed history and task reference to predicted/actual arms; keep all three views and allow “cannot tell.” An actual continuation movie is analyst context, not a replacement for a nominal predicted still. A still cannot establish an unobserved slip/recovery path or stable contact. No scores are invented if evidence is inadequate.

A slip that occurs and is repaired before the target time is not, by itself, an error of a correct endpoint prediction. “Ever dropped during the interval” requires temporal evidence beyond the current endpoint output. Keep endpoint physical facts, path events and eventual task success as separate labels.

First measure an outcome-informed ceiling on the fixed candidate bank, then compare identical judges on predicted versus actual matched futures. A result favouring actual views points to forecast/evidence problems, with domain-shift/readout controls still needed. Failure even with informative actual views points toward judging; uninformative actual views point toward observation/horizon. No successful candidate points toward proposals or task competence. These are diagnostic possibilities, not guaranteed conclusions.

Conditional standard interventions can then be tested: policy-generated near-miss transitions for prediction, task-specific grasp/placement scoring or calibration for judging, or changed proposals when no good choice exists. Compare an ordinary current/history/action outcome predictor and native value/scoring with matched label budgets. Do not assume the native scalar is a success probability. Keep originating episodes together and freeze a fresh confirmation set after development. No method, training intervention or novelty claim is endorsed now.

For an argmax selector, a monotone score recalibration alone cannot change the selected plan. A selection repair must improve consequential rankings and held-out task outcomes, rather than merely reduce a score-fitting loss. Predicted/actual examples for one executed branch share the same outcome-label budget.

Strongest objections: the ALOHA failure may not transfer; the community rates may reflect a different setup; a harder aggregate task can have zero choice headroom; occlusion can hide the needed fact; and changing horizons can create an apparent model/scorer problem. The small native-distribution qualification, explicit temporal contracts, positive controls, unknown labels and later grouped confirmation expose these risks without manufacturing failures.
