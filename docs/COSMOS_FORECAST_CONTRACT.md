# Cosmos forecast and branch record contract

**3 November 2026 update:** the user authorized modular Docker integration and GPU qualification. The earlier deferral statements below describe the 2 November handoff and are superseded for this bounded engineering stage. See [current architecture](ARCHITECTURE.md), [new source/asset audit](RUNTIME_SOURCE_AUDIT_2026-11-03.md), [next runtime stage](NEXT_RUNTIME_STAGE.md) and the root current state. Policy training and large experiment campaigns remain outside this allocation.

Checked 2 November 2026 against pinned source revisions. **The nominal RoboCasa forecast target is 32 recorded actions ahead, while the default execution prefix is 16. Near the end of a stored episode, the target image is clamped to the last stored observation.** These source-defined semantics must be kept separate from actual checkpoint behavior, which has not been tested here.

## Target and recording convention

The [RoboCasa configuration](https://github.com/NVlabs/cosmos-policy/blob/18a2accadf4e7a3531e56754102af5a24d2316da/cosmos_policy/config/experiment/cosmos_policy_experiment_configs.py#L206) sets chunk_size=32. For a starting row t in a stored episode of T rows, the [loader](https://github.com/NVlabs/cosmos-policy/blob/18a2accadf4e7a3531e56754102af5a24d2316da/cosmos_policy/datasets/robocasa_dataset.py#L826) chooses:

```text
future observation index = min(t + 32, T - 1)
actions = rows t through min(t + 32, T) - 1
if fewer than 32 actions remain: repeat the last action to fill the chunk
```

The inspected [regeneration code](https://github.com/NVlabs/cosmos-policy/blob/18a2accadf4e7a3531e56754102af5a24d2316da/cosmos_policy/experiments/robot/robocasa/regenerate_robocasa_dataset.py#L466) records images/proprioception before stepping the corresponding action. It stops after an action first succeeds and saves equal numbers of action and observation rows. It does not append that final action's successor image in the inspected save path. The [evaluation collector](https://github.com/NVlabs/cosmos-policy/blob/18a2accadf4e7a3531e56754102af5a24d2316da/cosmos_policy/experiments/robot/robocasa/run_robocasa_eval.py#L405) also records pre-action observations. Skipped no-op demonstrations are not stepped during regeneration; indices refer to retained recorded commands, not original unfiltered demo indices.

| Stored example | Image target | Available/padded actions | Meaning |
|---|---|---|---|
| T=100, t=5 | row 37 | 32 / 0 | Normal image after 32 recorded actions |
| T=40, t=8 | row 39 | 32 / 0 | Target is 31 actions ahead even without action padding |
| T=20, t=19 | row 19 | 1 / 31 | Target equals the current pre-final-action observation |

Thus the end clamp can supply a pre-success image together with an eventually successful outcome. This is a source observation, not a measured explanation of a model failure. We have not inspected actual training HDF5 artifacts, verified their regeneration provenance, or confirmed the checkpoint against its complete immutable model metadata.

The value target is the discounted return at that future-image index (gamma=0.99 in this config). Inference rescales/clips the decoded value to [0,1]. This does not establish that native value is a calibrated success probability. Wrist/left/right decoded slots are cameras at one target index; tokenizer frame duplication does not make them a future video.

## Two distinct execution questions

The official evaluation code [truncates each proposed chunk](https://github.com/NVlabs/cosmos-policy/blob/18a2accadf4e7a3531e56754102af5a24d2316da/cosmos_policy/experiments/robot/robocasa/run_robocasa_eval.py#L705) to the first 16 commands while keeping its original predicted future/value. Our collector must save the full 32-command candidate before any truncation.

1. **Nominal forecast comparison:** execute the same full candidate, with no replanning before the nominal 32-command horizon, and capture the corresponding real observation. This supplies the nominal matched reference for non-early-terminated branches, conditional on runtime image/action qualification.
2. **Official prefix decision:** execute 16 commands, then continue with a fixed policy. Retain its terminal outcome for utility analysis. An observation at elapsed step 32 under this changed continuation is not the realized counterpart of the original full-chunk forecast.

Retain every early success, failure and invalid setup. If termination precedes the nominal horizon, store the terminal observation/time and outcome, and mark the nominal image comparison unavailable. Do not impute a 32-step image, turn missing observations into failures, or silently exclude these states from overall opportunity/outcome accounting. Report eligibility/termination rates and recognize that the subset with matched images can be biased. Continuing after success would be a separate declared intervention.

The clamped training target depends on stored episode length. Do not expose hindsight future length to a live selector or retrospectively assign each generated image a known time from its eventual outcome. Online records carry nominal horizon 32 and explicit termination/truncation status; the model's individual generated image has no independently verified timestamp yet.

## Source-qualified execution defaults and remaining checks

- The compatible RoboCasa [Kitchen constructor](https://github.com/moojink/robocasa-cosmos-policy/blob/edd9a328b3ec98050f42d194c1419307a79c4d87/robocasa/environments/kitchen/kitchen.py#L204) defaults to 20 Hz. The inspected evaluation constructor does not override it. Nominal 32/16 commands correspond to 1.6/0.8 seconds of simulation at that rate, excluding inference and initialization. Verify instantiated values and timestamps before use.
- Seven model command coordinates are rescaled using dataset action min/max. The evaluator appends [0,0,0,0,-1] when the environment needs 12 coordinates. Preserve raw output, rescaled seven-coordinate command, appended environment command and actual controller input separately.
- The 426-byte pinned controller configuration was disassembled using pickletools, without unpickling/executing it. It specifies OSC_POSE, fixed impedance, input [-1,1], position output bounds ±0.05 and orientation bounds ±0.5, kp=150 and damping ratio=1.
- robosuite 1.5.1 [OSC source](https://github.com/ARISE-Initiative/robosuite/blob/a071383d53568ab798eb315c0e95357911be922d/robosuite/controllers/parts/arm/osc.py#L125) defaults to delta inputs in the base frame; its controller clips/rescales inputs. The serialized legacy `control_delta` flag alone does not prove the merged runtime configuration. Assert actual controller class, frame, goal-update mode and rate after construction.
- The inspected PandaGripper class maps negative/positive commands to open/close and accumulates `current_action`; confirm that actual instantiated gripper and mapping. Do not map this directly onto PandaSim's event semantics.
- Use the official image preprocessing and record camera identity/orientation, JPEG/crop/resize settings and raw/preprocessed hashes. Generated images and real images must be compared in a declared matching image domain; do not blindly apply the conditioning pipeline twice to decoded predictions.

These are source-level checks. No action adapter, inference path or physics/rendering behavior is qualified by them.

## Branch snapshot inventory

The pinned robosuite [flat state API](https://github.com/ARISE-Initiative/robosuite/blob/a071383d53568ab798eb315c0e95357911be922d/robosuite/utils/binding_utils.py#L1150) copies only time, qpos and qvel. Its setter asks for a subsequent forward call. Controller goals/references and gripper accumulators exist separately, so a flat state cannot be assumed to restore an arbitrary branch completely.

| Layer | Capture or reconstruct and verify | Status |
|---|---|---|
| Physics | Model/scene identity, time, qpos/qvel; audit ctrl, activation, applied forces and warm-start state relevant to this model | Flat API inspected; full inventory unresolved |
| Controller/robot | Goal pose, origin/reference frames, goal-update mode, gains/interpolators, gripper current_action, composite/base mode | Selected persistent fields inspected; runtime composition unresolved |
| Environment/task | Task identity, object/fixture metadata, horizon and counters, done/success state, wrappers, observation caches | Inventory proposed; exact fields unresolved |
| Randomness | Simulator/task generators, Python/NumPy/Torch streams, candidate and continuation seed schedule | No live audit |
| Model/observation | Raw and processed conditioning, instruction embedding, model config, caches; generation must not step environment | Fake-backend checks only |
| Rendering | Camera/settings and context lifecycle, fresh synchronized observations, health/sentinel check | No live audit; hashes alone insufficient |

First test identical-state/identical-stream replay. Separately define stochastic outcome repetitions with a declared randomness distribution. Do not mistake deterministic seed replay for an estimate of expected success. Prefer a source-audited full snapshot or a qualified deterministic reconstruction over claiming that seed+qpos restores everything.

## Draft records and CPU checks

The [prototype](../diagnostics/candidate_contract/contract.py) and [fixture](../diagnostics/candidate_contract/fixture.json) keep branch metadata, candidate predictions and outcome evidence separate. They preserve full actions, camera ordering and a pairing digest; expose a fixed scorer-input whitelist; reject duplicate seeds, nonfinite scores, partial action chunks and episode split leakage; and label early termination, missing images and different execution contracts without inventing outcomes.

The fake generation boundary detects changes to the caller-declared state fingerprint or conditioning. It cannot detect unlisted hidden simulator state. Hashes guard record consistency, not whether an upstream model actually generated a physically faithful action/image pair. The fixture uses symbolic image hashes and invented actions/outcomes; it is neither visual data nor Cosmos inference. This draft is not a production JSON loader or a simulator collector.

Source versions, blob hashes and inspected line ranges are in [COSMOS_SOURCE_AUDIT_2026-11-02.json](COSMOS_SOURCE_AUDIT_2026-11-02.json). The remaining source-only task is to resolve immutable checkpoint/statistics metadata and complete the instantiated controller/snapshot inventory. GPU and policy training remain deferred.
