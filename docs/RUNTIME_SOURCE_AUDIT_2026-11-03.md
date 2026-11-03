# Released assets and persistent state

Checked 3 November 2026. Read pinned source, official HF metadata and selected runtime preparation paths. Source inspection is distinct from checkpoint deserialization, actual dataset provenance and controller instantiation.

## Model asset findings

The policy repository is public and ungated at revision `4b2a04c80d97202f86127ebec80461e8016ec1dc`. Its [config](https://huggingface.co/nvidia/Cosmos-Policy-RoboCasa-Predict2-2B/blob/4b2a04c80d97202f86127ebec80461e8016ec1dc/config.json) corroborates actions 7×32, execution 16, three 224×224 views and proprio 9. It describes BF16 and 8.9 GB VRAM. These are publisher metadata, not local inference measurements or evidence about every checkpoint tensor. It does not establish the training dataset's pre-action/end-clamp provenance; retain the earlier source caveat.

| Required file | Published bytes | Qualification |
|---|---:|---|
| RoboCasa policy `.pt` | 3,913,017,345 | Immutable revision and LFS SHA256 recorded; not downloaded |
| RoboCasa T5 embeddings `.pkl` | 463,599,495 | Immutable revision and LFS SHA256 recorded; contents/coverage uninspected |
| Dataset statistics JSON | 2,314 | Downloaded and SHA256 checked; min/max arrays have action 7 and proprio 9 dimensions |
| Video tokenizer `.pth` from base-model repository | 507,609,880 | Revision and content SHA256 pinned after user granted access; not downloaded |

`configs/assets.lock.json` stores exact values and paths. Small config/statistics copies are versioned under `diagnostics/integration_2026-11-03/`. The policy [model card](https://huggingface.co/nvidia/Cosmos-Policy-RoboCasa-Predict2-2B/blob/4b2a04c80d97202f86127ebec80461e8016ec1dc/README.md) names NVIDIA One-Way Noncommercial License NSCLv1. Code carries its own source licenses; do not conflate them.

The separate [video-model repository](https://huggingface.co/nvidia/Cosmos-Predict2-2B-Video2World) is automatically gated under the publisher's NVIDIA Open Model License metadata, pinned to `f50c09f5d8ab133a90cac3f4886a6471e9ba3f18`. `hf download ... tokenizer/tokenizer.pth --revision ... --dry-run` returned access denied with the configured local account. No terms were accepted and no gate was bypassed. The user subsequently granted access; the repeated dry run succeeded. Authenticated file metadata now supplies SHA256 `38071ab59bd94681c686fa51d75a1968f64e470262043be31f7a094e442fd981`, saved in the lock. A Git blob hash for an LFS pointer is not the weight content hash.

The inspected inference loader accepts a local checkpoint and tokenizer override. Two configuration declarations resolve unused training checkpoints during import; the explicit two-site patch avoids those unrelated downloads. Text embeddings normally create a sibling lock file and can trigger online text encoding when missing. The project adapter requires a known instruction, verifies hashes, and populates the cache from the pinned file without writes. Joint generation still needs GPU memory/latency measurement and parity checks. The local 8 GB machine is not accepted for a model whose reported base path already exceeds its total VRAM.

## Controller composition established from source

Kitchen maps `PandaMobile` to `PandaOmron`. Its config converter loads robosuite's `default_pandaomron.json`, substitutes the legacy OSC arm config, supplies `GRIP`, and sets body ordering to `right,right_gripper,base,torso`. The composite type is `HYBRID_MOBILE_BASE`; base uses joint velocity, torso joint position. The final appended−1 mode selects arm behavior and makes OSC update its goals relative to the achieved pose. Seven commands are extended by `[0,0,0,0,-1]`; the last coordinate is semantically active, not inert padding.

The OSC class supplies delta/base-frame defaults when absent from the legacy arm config. Defaults and expected merged configuration are source-established. Actual actuator mapping, gripper class, timing and controller internals still require environment construction with assets. The import/composition probe reports its narrower scope explicitly.

Primary pinned paths: [Kitchen](https://github.com/moojink/robocasa-cosmos-policy/blob/edd9a328b3ec98050f42d194c1419307a79c4d87/robocasa/environments/kitchen/kitchen.py), [config conversion](https://github.com/moojink/robocasa-cosmos-policy/blob/edd9a328b3ec98050f42d194c1419307a79c4d87/robocasa/utils/config_utils.py), [robot defaults](https://github.com/ARISE-Initiative/robosuite/blob/a071383d53568ab798eb315c0e95357911be922d/robosuite/controllers/config/robots/default_pandaomron.json), [composite controller](https://github.com/ARISE-Initiative/robosuite/blob/a071383d53568ab798eb315c0e95357911be922d/robosuite/controllers/composite/composite_controller.py).

## State inventory for the first development task

Use `TurnOffMicrowave` only as a predeclared engineering task, not selected evidence of ranking headroom. This is a source inventory for that runtime family; there is no generic, proven arbitrary-task snapshot implementation.

| Domain | Persistent fields or required reconstruction | Consequence |
|---|---|---|
| MuJoCo integration | time,qpos,qvel,act,ctrl,applied forces,warmstart,mocap/user/plugin state as applicable; identical model/XML/assets/options | Flat robosuite state is insufficient. Inspect actual model counts and use integration-state API only for physics, not the whole environment. |
| OSC arm | goal_pos/ori, origin_pos/ori, references, goal-update mode, gains/interpolator and cached state | Forwarding physics alone does not reset controller history. |
| Mobile/base/torso | action split/order, base goal velocity/init frame, torso goal qpos, applied action buffers |−1 mode is part of execution contract; preserve robot/controller state. |
| Gripper/robot | gripper current_action accumulator; controller references and robot recent-action/state buffers | Some telemetry buffers may be noncausal; verify before excluding them. |
| Task fixtures | microwave `_turned_on`; task behavior, placement/object/fixture metadata, episode identity | The success-relevant latch is not derived solely from qpos/qvel. |
| Environment | timestep,cur_time,done,hard/deterministic-reset flags, `_ep_meta`, wrappers | Outcome/horizon/reset semantics must match. |
| Observations | `_obs_cache`; each Observable's time_since_last_sample,current_delay,current_observed_value,sampled flag and sensor/filter config | A forced observation can change cached/sampled state; observing is not automatically pure. |
| Random streams | env.rng.bit_generator.state, Python, NumPy, model TorchCPU/CUDA and candidate/continuation schedules | Separate generation randomness from branch execution; no arbitrary reseeding equivalence claim. |
| Rendering | camera model/config, image orientation, context lifecycle and fresh observations | Cannot serialize an OpenGL context as physics state; validate the chosen reconstruction lifecycle. |

The [microwave fixture](https://github.com/moojink/robocasa-cosmos-policy/blob/edd9a328b3ec98050f42d194c1419307a79c4d87/robocasa/models/fixtures/microwave.py) mutates `_turned_on` from door/button contact. [Task success](https://github.com/moojink/robocasa-cosmos-policy/blob/edd9a328b3ec98050f42d194c1419307a79c4d87/robocasa/environments/kitchen/single_stage/kitchen_microwave.py) uses it and gripper distance. Kitchen updates fixture states after the parent's post-action call; preserve the official evaluator's subsequent `_check_success()` timing. [Observable](https://github.com/ARISE-Initiative/robosuite/blob/a071383d53568ab798eb315c0e95357911be922d/robosuite/utils/observables.py) stores sample timing and values separately from physics. [Environment base](https://github.com/ARISE-Initiative/robosuite/blob/a071383d53568ab798eb315c0e95357911be922d/robosuite/environments/base.py) stores counters, RNG and observation caches.

Decision: first reconstruct a fresh process/environment from the recorded episode configuration and seed, then replay the complete recorded prefix including settling, with identical random streams. Compare all declared fields and images before executing a candidate. Treat this as a procedure to qualify, not an already deterministic restore. The earlier October audit's specific code/fix remains unlocated; the new known-scene EGL check is an independent primitive diagnostic, not its reproduction or proof of healthy RoboCasa/inference coexistence.


## Bounded rendering-release recheck

On 3 November, reopened [the primary paper](https://arxiv.org/html/2610.41970v1), inspected release mentions and §6 mechanism text, and ran two bounded release/code searches. No usable detector/fix repository URL was established. The paper describes a framebuffer marker surviving failed renders and attributes corruption to context destruction during hard resets; these remain author claims, not local reproduction. The new primitive-scene probe exercises fresh contexts and geometry response; it does not implement their sentinel or certify the kitchen lifecycle.

The owned arm-configuration dictionary was compared exactly against the pinned 426-byte pickle using a restricted unpickler that forbids class/global construction: equal. This verifies source data parity, not a live controller.
