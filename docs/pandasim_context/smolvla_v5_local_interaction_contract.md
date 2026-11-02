# SmolVLA V5 Local Interaction Contract

Status: active wire contract. Corrected sequential dataset semantics are
versioned separately from the unchanged ROS shape.

For corrected realized-transition capture, the required semantics are below.
Planned-path spatial and full-task query-group datasets use separately versioned
labels described later; they do not use measured-transition targets merely
because they share the V5 wire shape.

```text
wire_contract: pandavla_smolvla_v5_local_interaction
action_label_semantics: pandavla_v5_realized_transition_h4_v1
chunk_semantics: four_sequential_control_intervals
history_semantics: recorded_boundary_transition_v1
gripper_event_semantics: single_transition_latched_v1
```

V6-F and V6-G checkpoints/data use legacy residual-per-row labels. They remain
immutable and callable as operational references, but must never be mixed with
corrected-transition training. See
[`v6i_corrected_xy_grounding_pilot.md`](/home/nir-sassy/SAIL/PandaSim/docs/v6i_corrected_xy_grounding_pilot.md).

For simulator runs, collect nominal teacher data and evaluate policies in
`monitor_only`. Teacher correction from a trusted boundary is also
monitor-only. Use `protected` only to extract/mine learned-policy error states.
Runtime enforcement mode does not change the V5 wire shape or label semantics.

Historical software smokes are not the selected training recipe. Grounding
collection moved beyond the nested historical Level 0/1/2 ranges. The
current continuous-workspace workflow keeps non-overlapping residual bands but
samples 120 independent absolute tray locations, with the block centered in
the tray, so visual grounding cannot rely on a fixed workspace coordinate.
See
[`v5_continuous_workspace_collection.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_continuous_workspace_collection.md).
For broad/generalization data, use domain-randomized V5 disassembly profiles
only after RTX preview and teacher-quality smoke checks pass.

Current conversion validation accepts 295/387 historical episodes, 9,145
realized transitions, and 3,268 complete h4 samples. Those rows have unavailable
capture timing and remain `physics_unobserved`; they are ordinary nominal
evidence only, never trusted recovery.

V5 is the active PandaVLA near-contact manipulation contract. It keeps the
wrist/local RGB layout, cuMotion teacher path, local-frame short chunks, and
contact-servo labels, but changes the gripper output from four phase scores to
one continuous transition event plus a runtime latch.

An experimental spatial-subgoal label contract now reuses the same V5 ROS
shape while targeting genuine future 5–10 mm boundaries and executing only row
0 before re-observation. It must not be mixed with corrected 5 Hz transition
labels. See
[`v5_spatial_subgoal_contract.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_spatial_subgoal_contract.md).

```text
schema_version: pandavla_smolvla_v5_local_interaction
representation: local_tcp_delta_yaw_gripper_event
observation state length: 32
action_dim: 5
default action_horizon: 4
execute_horizon: checkpoint/experiment-selected; not implied by h4
control_dt_sec: selected and frozen by real capture-frequency calibration
```

V4 proved the semantic problem: close and hold must be treated as events, not
as a weak aperture scalar. V5 keeps those semantics in metadata, but exposes a
continuous event scalar because SmolVLA/LeRobot train continuous action vectors
more naturally than a custom categorical phase head.

## Observation

V5 uses the current disassembly default camera layout:

```text
PANDAVLA_VLA_CAMERA_LAYOUT=wrist_local
PANDAVLA_OBSERVATION_PROFILE=pandavla_v4_wrist_rgb_v1

camera1 = front/global overview
camera2 = wrist/local gripper-contact view
camera3 = right/side overview
```

The 32D policy state is:

```text
panda_joint1..panda_joint7,
gripper_opening_m,
tcp_x_m, tcp_y_m, tcp_z_m,
tcp_roll_sin, tcp_roll_cos,
tcp_pitch_sin, tcp_pitch_cos,
tcp_yaw_sin, tcp_yaw_cos,
prev_dx_local_norm,
prev_dy_local_norm,
prev_dz_local_norm,
prev_dyaw_norm,
prev_gripper_event,
gripper_latched_closed,
prev_tcp_x_m, prev_tcp_y_m, prev_tcp_z_m,
prev_tcp_roll_sin, prev_tcp_roll_cos,
prev_tcp_pitch_sin, prev_tcp_pitch_cos,
prev_tcp_yaw_sin, prev_tcp_yaw_cos
```

Roll and pitch are observations because wrist-camera geometry depends on tool
orientation. V5 still predicts only local `dx, dy, dz, dyaw`; object/block pose
remains teacher/evaluation metadata, not model input.

## Backend State Profiles

The canonical PandaVLA V5 wire/dataset contract remains 32D. Backends that need
a different internal proprio shape must use a named state profile instead of
silently truncating or padding.

The first such profile is for LeRobot X-VLA:

```text
observation_state_profile: pandavla_v5_xvla_state20_v1
canonical PandaVLA payload: V5 state[32]
native X-VLA trainer/sidecar input: state[20]
```

`pandavla_v5_xvla_state20_v1` keeps joints, gripper opening, TCP xyz, TCP yaw,
previous local action, previous gripper event, latch state, and previous TCP Z.
It drops roll/pitch and extra previous pose/orientation fields to match the
public `lerobot/xvla-base` checkpoint geometry. This profile is X-VLA-specific;
it does not change the canonical V5 contract or SmolVLA V5 training.

## Action

V5 action rows are row-major `horizon x 5` floats:

```text
dx_local,
dy_local,
dz_local,
dyaw,
gripper_event
```

Motion scales match V4:

```text
dx_local, dy_local, dz_local: normalized by 0.04 m
dyaw: normalized by 0.35 rad
```

### Sequential label meaning

For observation boundary `Tt`, a corrected motion row is the measured
transition `Tt -> Tt+1`, expressed in the local TCP frame at `Tt`. An h4 target
requires five genuine consecutive observations and four valid transitions.
The final boundary has no training action and is persisted as a
`pandavla_boundary_observation_v1` sidecar.

Goal residuals remain useful diagnostics but are not sequential labels. A
4 cm target reached through four 1 cm moves is labelled
`1 cm, 1 cm, 1 cm, 1 cm`; it is not labelled
`4 cm, 3 cm, 2 cm, 1 cm`.

For freshly recorded corrected rows, measured capture-timestamp gaps,
clipping, unrepresentable roll/pitch changes, replacement boundaries, or
inconsistent history create hard chunk boundaries. Preparation cannot form h4
targets across them. A spatially unrepresentable interval invalidates that
label and the immediately dependent history row; it does not interrupt the
teacher's physical execution. Recording resumes only after a later genuine
transition re-establishes representable previous-action history.

Fresh V5 timing is dataset-specific, not an implicit 10 Hz property. A
production dataset must declare:

```text
timing_fidelity: recorded_capture_async_v1
capture_frequency_hz: <confirmed integer frequency>
control_dt_sec: 1 / capture_frequency_hz
interval_tolerance_fraction: 0.15
capture_pipeline_version: <version>
calibration_sha256: <confirmed calibration artifact>
```

The collector freezes coherent camera, robot/TCP, object, teacher, and gripper
state from source-stamped ROS caches. Images and records are persisted by one
ordered writer actor; disk latency is not used as observation time. Missed
deadlines are skipped and form a hard chunk boundary—there is no burst
backfill, interpolation, or stale-state reuse.

Reuse the confirmed calibration for the unchanged production pipeline. After
relevant source-stream, persistence, or infrastructure changes, qualify cadence
again with the calibration workflow:

```bash
./scripts/docker/run_v5_capture_frequency_calibration.sh
```

The default workflow tests descending candidates, but a focused maximum can be
declared when a conservative rate is already sufficient. The final focused
run tested 5 Hz only; it does not claim that every higher rate is impossible.
It measured a 29.2502 Hz complete source stream, passed stationary and
slow-writer probes, and required exact physical-command replay plus matching
realized starts for aligned, cardinal, and diagonal recorder-on/off controls.

Five hertz is now confirmed for production (`control_dt_sec=0.2`). Its
2,231-second soak produced 3,509/3,509 coherent scheduled boundaries, eligible
intervals of 0.170005-0.226840 seconds, a 1.5625% queue high-water mark, and no
capture or writer fault. One ordinary teacher descend-tolerance failure among
41 attempts succeeded on retry and is reported separately from collector
failures. Only paired evidence may claim that recording changed teacher
behavior.

The confirmed artifact and full operating guide are in
`docs/v5_async_collector.md`. Production recording must provide that confirmed
calibration path and use 5 Hz. The uncalibrated override remains restricted to
non-production diagnostics.

Historical V5 rows are different: their `timestamp_unix` was assigned when
buffered rows were written, so it is not a capture clock. Converted historical
rows use spatial/index adjacency and declare
`timing_fidelity=legacy_capture_clock_unavailable` with
`capture_interval_sec=null`. Their nominal `control_dt_sec` is retained only
as `legacy_declared_control_dt_sec`; it is never reported as measured timing.
LeRobot export may still require an integer `fps` for serialization, so these
exports explicitly declare `fps_semantics=legacy_declared_not_measured` and
omit measured `control_dt_sec`. Training manifests preserve both labels.
Missing or mixed timing-fidelity metadata is a hard preparation error.

`gripper_event` is a transition command:

```text
+1.0 = close now
 0.0 = no new gripper transition
-1.0 = open now
```

Runtime thresholds:

```text
close if gripper_event >= +0.5
open  if gripper_event <= -0.5
otherwise no event
```

Runtime latch:

```text
close event -> physically close gripper and set latched_closed=true
no event    -> keep current gripper state
open event  -> physically open gripper and set latched_closed=false
```

## Dataset Labels

Corrected V5 recording uses measured boundary transitions:

- each motion row is derived from exact `Tt` and `Tt+1` poses;
- `gripper_event=+1` appears only on the interval where physical close begins;
- closed dwell/lift rows use event `0` and latch=true;
- grasp-and-lift data contains no open event;
- old actions are retained only as conversion lineage;
- legacy goal-residual rows are explicitly marked and cannot be mixed.

For a genuine full pick-and-place episode, the same wire field represents two
single transitions rather than a repeated phase label:

- exactly one `+1` on the boundary where physical closing begins;
- exactly one `-1` on the boundary where physical opening begins;
- latch `false -> true` after close, remaining true through transport/lowering,
  then `true -> false` after open and through retreat;
- event `0` on all intervening close-dwell, lift, carry, lower, settle, and
  retreat boundaries;
- no h4 target or state32 history may cross an ambiguous/rejected transition,
  episode boundary, or provenance boundary.

The historical statement that grasp-and-lift data contains no open event
remains true. It must not be reused to omit the genuine open transition from a
new placement corpus.

### Coherent-e3 planned-path labels

The fresh-base full-task program uses a stricter versioned dataset contract:

```text
action_label_semantics: pandavla_v5_planned_path_coherent_e3_h4_v3
chunk_semantics: three_planned_subgoals_then_genuine_reobservation_h4_v1
history_semantics: completed_coherent_e3_query_boundary_v1
runtime_execute_horizon: 3
```

This contract is event-driven even though source cameras continue recording at
5 Hz. A genuine `command_boundary_pre` observation is followed by the exact
one-to-three cuMotion subgoals selected from that measured state. Short groups
are completed by no-motion rows. The runtime executes rows 0--2, completes the
fixed spatial targets, and then captures a new observation. Passive camera
frames recorded while that command is still executing are not policy query
inputs.

For native LeRobot h4 loading, each query is stored as a small carrier episode:
row 0 is the genuine query observation, rows 1--2 carry the rest of its action
group, and row 3 carries the next genuine query's row-0 target. Carrier rows
reuse explicitly hashed source bytes and are marked
`trainer_sample_eligible=false`; a frozen schedule may select only row 0.

Close/open transitions execute at genuine query boundaries. Consequently each
event appears at horizon 0 for its own query and horizon 3 for the preceding
query. Horizons 1--2 are intentionally `no_event`; manufacturing positives at
those horizons would change the coherent-e3 deployment contract. History at
the next genuine query stores the final selected row as previous action/event,
folds all selected transitions into the persistent latch, and uses the
measured post-command TCP pose.

Semantic phases are preserved as metadata:

```text
gripper_phase_target: keep_open | close_now | hold_closed | open_now
gripper_event_target: -1 | 0 | +1
close_allowed
hold_required
trace_eligible
failure_reason
```

The old close/open window and target-fraction environment variables are
legacy-reproduction controls only. Corrected collection forbids repeated
transition labels. A physical close dwell may contribute genuine observations,
but only its first interval has `+1`; later intervals have event `0` and a
closed latch.

V6-I balances gripper representation at the complete-sample level: 15% of
common h4 samples contain one close transition, horizon positions 0–3 are
balanced, and every close-positive has a unique geometry-matched event-0 hard
negative. Raw action-row event share is reported but is not the balancing
target.

The continuous-workspace corpus preserves every complete grasp episode, then
derives a separate full-task reference view with a 25–27% close-containing h4
share, equal close horizons 0–3, exactly one event per positive, and one
geometry-matched event-0 hard negative per positive. This is view construction,
not repeated close labeling and not episode duplication.

The completed continuous-workspace corpus is:

```text
outputs/analysis/v5_continuous_workspace_collection_20260728_155657/
```

Its 600 active episodes produce 49,868 complete h4 samples. The derived
alignment view contains 5,918 samples, including 994 genuine 1–5 mm
corrections; the full-task reference contains 9,200 samples at a 26%
close-containing share with equal close horizons. These are corrected
realized-transition V5 samples at the calibrated 5 Hz cadence; they are not
spatial-subgoal labels.

The old minimum-row calibration and `PANDAVLA_V5_MIN_EPISODE_ROWS` remain
historical-reproduction controls, not a reason to invent observations or pad
episodes by doing nothing. Current capture and each derived query manifest
must preserve genuine boundaries, explicit invalid intervals, and its declared
tail/padding semantics. Passive row count is not close-event exposure.

## Domain-Randomized Collection

V5 datasets may opt into domain randomization with:

```text
PANDAVLA_DOMAIN_RANDOMIZATION_ENABLED=true
PANDAVLA_DOMAIN_RANDOMIZATION_PROFILE=<profile>
```

The V5 contract state/action dimensions do not change. Randomization metadata
is recorded in the canonical manifest and per episode; object poses remain
teacher/evaluation metadata, not model inputs. V1 randomizes geometry,
materials, lighting, and camera1/camera3 pose/FOV. It keeps physics and
camera2/wrist fixed. See `docs/domain_randomization.md`.

## Training

The selected B2/O3 recipe uses the continuous action path with **unweighted**
event and motion loss, no RA-BC or sample weighting. The event scalar is one
action coordinate, not a probability or separate categorical head. Historical
event/contact weighting settings remain callable for reproduction, not current
defaults. Use the exact experiment config for trainable modules and schedule.

Balance gripper exposure in complete samples, not by repeating physical events.
The full-task v3 h0/h3 distribution differs intentionally from earlier
equal-horizon realized-transition views. See [training](/home/nir-sassy/SAIL/PandaSim/docs/smolvla_training.md)
and the [full-task program](/home/nir-sassy/SAIL/PandaSim/docs/v5_fresh_base_near_contact_pick_place_program.md).

## Runtime

Select wire shape and runtime independently. For a corrected-transition
row-by-row control, for example:

```text
PANDAVLA_VLA_CONTRACT_VERSION=v5
PANDAVLA_V5_ACTION_HORIZON=4
PANDAVLA_V5_EXECUTE_HORIZON=<checkpoint-or-frozen-experiment-horizon>
PANDAVLA_V5_CHUNK_EXECUTION=row_by_row
```

V5 supports six execution modes:

```text
row_by_row                           corrected-transition control; plans/executes one selected row at a time
final_pose_legacy                    rollback/control mode; planner receives only the final target pose
planner_waypoints                    coherent selected-waypoint execution; also used for qualified planned-path policies
planner_waypoints_with_row_fallback  hybrid diagnostic; retry failed waypoint-chain planning as row-by-row
planner_waypoints_prefix_then_requery profiler-only diagnostic; execute feasible prefix rows, then re-query policy
spatial_subgoal                     experimental checkpoint-selected e1 fixed-target execution followed by re-observation
```

`smooth_chunk` and `chunk` remain accepted aliases for `planner_waypoints` so
older wrappers keep running.

The task manager composes uninterrupted local motion rows into base-frame TCP
waypoints and splits only around decoded close/open events. In
`planner_waypoints` mode, those waypoints are carried in `metadata_json` and the
MoveIt/cuMotion planner plans through each waypoint, concatenating the resulting
joint trajectories into one `TrajectoryPlan` for `panda_robot_api`. This remains
inside the normal `planner/plan_motion -> panda_robot_api` boundary; it is not a
direct controller shortcut. Older legacy-label waypoint failures do not
invalidate the subsequently qualified coherent planned-path runtime. The
lift-only B2/O3 pair selected e3; full-task e3/e4 comparisons use the same
checkpoint and explicit execute-horizon overrides. E4 executes all four
predicted rows, including h3; it does not relabel the coherent-e3 v3 dataset.
Global defaults and checkpoint metadata remain unchanged. See
[current research state](current_research_state.md).
`planner_waypoints_with_row_fallback` is diagnostic: it records the strict
waypoint failure and whether row-by-row could solve the same h4 rows.
`planner_waypoints_prefix_then_requery` is only valid in the profiler rollout
loop. One-shot task-manager execution rejects it with
`v5_prefix_then_requery_requires_rollout_loop` because it needs a live re-query
after a feasible prefix has executed.

Waypoint-chain planning uses explicit per-waypoint budgets:

```text
PANDAVLA_V5_WAYPOINT_IK_TIMEOUT_SEC=2.0
PANDAVLA_V5_WAYPOINT_PLAN_TIME_SEC=2.0
PANDAVLA_V5_WAYPOINT_TIMEOUT_BUFFER_SEC=1.0
```

These prevent short h4 macros from accidentally dividing a tiny total timeout
across all waypoints.

V5 history is finalized from observed post-execution robot state. The sidecar
stores the selected rows from query `N` as pending history, then query `N+1`
uses the current measured TCP pose plus the last executed row to populate
`prev_*` fields. For multirow execution, previous-action and previous-event
remain the final selected interval, while the persistent gripper latch folds
every selected close/open transition in order. This prevents a chunk such as
`[close_now, no_event]` from reporting an open latch at the next observation.
Repeated same-step queries do not advance history, and `step_index=0` resets
both pending and finalized history.

V5 arm execution uses `PANDAVLA_ARM_V5_GOAL_TOLERANCE`, defaulting to the V4
VLA tolerance. Profiler artifacts record waypoint diagnostics such as waypoint
count, commanded segment length, final observed TCP-to-final-waypoint error, and
metric quality. These fields are for evaluation/debugging only; they are not
model inputs.

Current limitations: waypoint-chain trajectories are built by concatenating
planner segments. Retiming for velocity continuity and collision-aware IK remain
follow-up work. Stopping or slowing at gripper close/open splits is acceptable;
ordinary motion waypoints should be evaluated for unnecessary stop-and-go.

## Action-Trace Replay

V5 profiler runs write `v5_action_trace.jsonl` for live policy queries. Each
record stores exact h4 rows, decoded events, robot/TCP/object state, model and
profile identifiers, camera fidelity, planner budgets, and run seeds. V2 traces
add exact state32/history, request-local sampling metadata, and request-image
hashes with image references. Older v1 traces remain replay-compatible but do
not prove missing exact history or image fidelity. Verify the declared schema
and referenced image bytes instead of treating a reconstructed legacy query
as an exact observation.

Replay uses those saved rows without calling `vla/query_action_sequence`:

```bash
TRACE_PATH=outputs/.../v5_action_trace.jsonl \
PANDAVLA_V5_CHUNK_EXECUTION=row_by_row \
./scripts/docker/run_isaac_v5_action_trace_replay.sh
```

The replay wrapper restores the saved scene and robot start through
`planner/plan_motion -> panda_robot_api`, then executes the same rows through
`row_by_row`, `final_pose_legacy`, `planner_waypoints`, or
`planner_waypoints_with_row_fallback`. Outputs include normal `summary.json`
and `steps.jsonl` plus replay aliases:

```text
v5_trace_replay_summary.json
v5_trace_replay_steps.jsonl
```

Use action-trace replay before changing training or declaring an execution mode
better/worse. It answers:

```text
same start state + same predicted V5 rows + different executor mode = executor difference
different predicted V5 rows = policy/model difference
```

## Evaluation

V5 should be judged by:

- local/base-frame motion error,
- gripper-event regression error,
- close/open event precision, recall, and F1,
- raw close score near contact gate,
- close missed despite contact gate,
- close before contact,
- hold-through-lift via runtime latch,
- object lift/removal,
- final task success.

For near-contact Level 2 models, full place/release success is not the only
score. Profiler summaries include tiered scoring:

```text
Tier 0: executor did not fail before contact attempt
Tier 1: strict XY/Z contact gate reached
Tier 2: close event emitted
Tier 3: physical close sent
Tier 4: object lifted
Tier 5: hold-through-lift
Tier 6: full place/release success
```

`model_quality_label` and `executor_outcome` separate useful near-contact model
behavior from executor failures such as waypoint IK/plan/execute errors.

Score event geometry immediately before the physical transition, after earlier
rows execute. Future-row flags evaluated at the query boundary are not physical
premature-close counts. Soft continuation can still execute a queued gripper
transition before re-observation; retain that ordering in causal analysis.

For full-task scoring, use common-frame release/retreat geometry and report
both 5 mm-inset and zero-extra-inset placement. Physical completion outranks
earlier recovered tolerance warnings; raw executor and contact evidence remain
separate. See [evaluation](evaluation_quickstart.md) for current procedures and
[the documentation index](/home/nir-sassy/SAIL/PandaSim/docs/README.md) for completed curriculum experiments.
