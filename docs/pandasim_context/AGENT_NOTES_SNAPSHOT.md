# PandaVLA Agent Notes

Low-context orientation; detailed evidence belongs in `docs/` and ignored
`outputs/`. Start with [current research state](current_research_state.md)
and the [documentation index](/home/nir-sassy/SAIL/PandaSim/docs/README.md). Historical plans do not authorize
new experiments or override current defaults.

## Architecture

ROS 2 Jazzy, Dockerized Isaac preferred; Gazebo is a compatibility fallback.

```text
command / teacher / recorder / VLA
  -> panda_task_manager -> planner/plan_motion -> panda_robot_api -> simulator
```

Learned policies use VLA services and the robot API, never simulator controllers
or privileged object poses directly. Preserve existing ROS interfaces.

## Current evidence and scope

- [Motion-only cross-query encoding](/home/nir-sassy/SAIL/PandaSim/docs/v5_motion_only_cross_query_results.md):
  all 256 slots complete. Ready L/e3,L/e4,M/e3,M/e4 = 23/32/18/32 of 48;
  near-contact = 7/13/10/13 of 16. Five invalid setups, zero exhausted slots;
  cleanup verified. Modified labels did not improve aggregate e4 counts.
  Frozen paired analysis is complete: Ready M/e4−L/e4 = 0 points,
  95% interval [−14.58, 14.58]. Offline predictions were not performed; the
  earlier Ready checkpoint rerun is deferred/out of scope. Program closed;
  no runtime promotion. See [closure](/home/nir-sassy/SAIL/PandaSim/docs/v5_motion_only_study_closure.md).
  Earlier Ready 10/12 is a different panel/checkpoint/scoring basis, not a
  matched regression test.

- Paper direction: [small-VLA adaptation and execution](/home/nir-sassy/SAIL/PandaSim/docs/paper/adaptation_execution_direction.md).
  Integrate existing training and runtime evidence; keep development selection
  separate from final capability. The runtime/h3 program remains closed.
  New experiments require separate explicit approval, not a paper handoff.
- Runtime/h3 diagnostics are **closed**, accepted at `66a6a7b`. The subsequent
  [paper evidence handoff](/home/nir-sassy/SAIL/PandaSim/docs/v5_runtime_paper_evidence_handoff.md) uses existing
  artifacts only and authorizes no new runs. Keep private paper snapshots local;
  no algorithmic/general-task or h3-only explanation of the e4 gain is established.
- [Native-e4 repeatability](/home/nir-sassy/SAIL/PandaSim/docs/v5_native_e4_repeatability.md): 12 valid
  rollouts, two separated passes on six selected identities; strict 3/6 then
  6/6, zero-margin 4/6 then 6/6. All paths separated before opening; matching
  noise was not identical observations. No physics/render/capture cause is
  identified, no runtime change promoted, no follow-up authorized. Original
  panel accounting now separates seven invalid attempts from zero exhausted
  identities; historical artifacts remain preserved.
- The [runtime-evidence panel](/home/nir-sassy/SAIL/PandaSim/docs/v5_paper_runtime_evidence.md) completed
  192/192 valid trials on 32 fresh near-contact cells. Strict A=e3/B=e4/C=e4
  suppress-h3-open scores: seed 20260818 **24/31/27 of 32**; seed 20260819
  **27/27/29 of 32**. E4 improvement is supported for the first checkpoint,
  not both; a consistent h3-open completion benefit is inconclusive. All
  seven invalid setup attempts are preserved. Fresh measured-scene checks
  catch bad resets before query 0. No defaults change.
- [Ready capability program](/home/nir-sassy/SAIL/PandaSim/docs/v5_ready_full_task_extension_plan.md) is
  complete. The original frozen allocation ended
  at 164/200, but the approved continuous-plan/post-hoc conversion refill reused
  those 164 episodes plus ten valid prior siblings and 26 new continuous-plan
  episodes. The required 200 are now complete at 160/16/24; this is not reduced-
  corpus training. Native preparation passed with 28,118/4,821/1,853 train/
  validation/test queries and unchanged parent processors. The original 20K
  continuation scored Ready 8/12 and near-contact 7/8, missing its 9/12 gate.
  The separately approved clean 40K restart from the immutable parent used the
  same frozen corpus and original 40K schedule. On the same previously opened
  panel it scored Ready **10/12** and near-contact **7/8**, versus parent 0/12
  and 7/8; all declared gates passed and the decision is
  `ready_extension_demonstrated`. This is direct repeated-panel evidence, not a
  new sealed confirmation, and it does not automatically promote a runtime or
  hardware policy. All 60 physical slots completed; one invalid pre-query setup
  was retried and no identity exhausted.

- Lift-only control: locked B2/O3 40K pair (training seeds 20260818/20260819),
  coherent fixed e3. Coherent e2 is its rollback; metadata-declared e1 is its
  matched control. See the completed
  [capability map](/home/nir-sassy/SAIL/PandaSim/docs/v5_b2_o3_e2_capability_expansion_program.md).
- Full pick-place: the matched lift-policy-warm-start 40K pair is distinct from
  those lift-only checkpoints. Fresh-base full-task training was seed-dependent.
- Near-contact evidence: warm-start seed-20260818 40K with coherent e4 scored 92/96
  strict versus archived e3 79/96 on the original 32 cells x three inference
  bases; zero-margin 93/96 versus 81/96. Medium improved 15/24 to 23/24, wide
  23/24 to 24/24, and mean queries fell 42.70 to 27.94. First open executed at
  h3 in 91/96 cases. See [full analysis](/home/nir-sassy/SAIL/PandaSim/docs/v5_coherent_e4_original96.md).
- Ready diagnostic: teacher 4/4; the same full-task e4 policy never closed in
  four attempts (three 62-query misses; one MoveIt-crash-censored at query 40).
  Near-contact success does not imply Ready approach ability. See the
  [Ready report](/home/nir-sassy/SAIL/PandaSim/docs/v5_ready_pick_place_e4_diagnostic.md); no training followed.
- E4 is the stronger tested full-task runtime candidate, **not a changed global
  default**. The earlier [24-new-cell comparison](/home/nir-sassy/SAIL/PandaSim/docs/v5_coherent_e3_e4_confirmation.md)
  also favored e4 but had a wide success-rate interval. Do not pool these panels
  or present reused identities as new independent scenes.
- Remaining e4 misses: two early grasp losses, one MoveIt process crash after
  placement, one strict-inset-only miss. Contact counts did not improve; two
  successful close-gate warnings and redundant events remain descriptive.
- Current-query event training and pending-open controls are completed,
  non-promoted diagnostics. No event head, threshold, or pending-open rule is
  enabled by default. V6-F `015000` remains the operational fallback.
- No broad collection, training, Ready experiment, recovery mixture, RL, or
  hardware/protected promotion is authorized merely by this handoff.

## Contract invariants

```text
wire: pandavla_smolvla_v5_local_interaction
observation: wrist/local RGB + state32
action: h4 x 5 [dx_local, dy_local, dz_local, dyaw, gripper_event]
```

Label semantics are separate from wire shape and execution horizon:

- realized transitions: `pandavla_v5_realized_transition_h4_v1`;
- planned spatial targets: `pandavla_v5_planned_path_spatial_subgoal_h4_v2`;
- full-task query groups: `pandavla_v5_planned_path_coherent_e3_h4_v3`.

Never mix these or legacy residual labels. For full-task v3 data, only genuine
`command_boundary_pre` observations are trainer inputs; passive 5 Hz captures
and target-carrier rows are not. Rows 0–2 are one recorded cuMotion group;
row 3 is the next genuine query's row 0. Event positives occur at h0/h3, not
fabricated h1/h2. E4 evaluation does not rename or convert this dataset.

The event scalar is continuous and unweighted in the selected recipe, not a
probability or separate categorical head. Record one close and, for placement,
one open. Fold all selected events into the persistent latch while retaining
the final selected row as previous-action/event history. See the
[V5 contract](smolvla_v5_local_interaction_contract.md).

## Operating modes and scoring

- Nominal teacher collection, normal policy evaluation, and teacher correction:
  `monitor_only` (physics evidence, no safety-layer blocking or stops).
- Learned-policy error-state extraction/recovery mining: `protected`.
- Explicit low-energy contact tests: `diagnostic`; parity only: explicit `off`.
- Monitor-only runs cannot supply trusted recovery. Missing required telemetry
  is setup-invalid, not evidence of an observed collision.
- Normal monitor-only evaluation continues ordinary final-joint-tolerance
  misses only after at least 2 mm measured TCP motion. Count recognized,
  continued, and terminal failures. Protected remains strict.
- **A queued gripper transition may still execute after a continued arm miss
  before re-observation.** Do not claim continuation always immediately queries
  the model. Preserve this caveat; do not add task-specific event bans.
- Judge closes at their physical execution geometry, after preceding motion.
  Query-boundary future-close flags are not actual premature-close counts.
- Full-task success requires stable release inside the footprint plus retreat
  in a common frame (`pandavla_full_pick_place_panda_base_retreat_v2`). Report
  5 mm-inset and zero-extra-inset scores separately. A recovered warning cannot
  overwrite physical completion. Read raw steps, not generic last-error strings.

## Stable infrastructure

- Fresh V5 capture: calibrated asynchronous 5 Hz (`control_dt_sec=0.2`), exact
  source stamps, ordered writer; [collector guide](/home/nir-sassy/SAIL/PandaSim/docs/v5_async_collector.md).
- Disassembly drive: `precision_v1`; generic Isaac: `asset_default`. Rollback:
  `PANDAVLA_ISAAC_ARM_DRIVE_PROFILE=asset_default`.
- Use native Panda bodies/global PhysX reports, not synthetic finger colliders.
- [Persistent evaluation](persistent_isaac_evaluation.md) is serial,
  fixed-checkpoint, monitor-only, with fresh per-cell restore/profiler and exact
  request-seed attestations. No parallel Isaac stacks or hot-swapping models.
  Preserve infrastructure failures and use hash-valid resume after cleanup.
- GUI: use the RTX wrapper, verify checkpoint/device/horizon/query budget,
  restore with zero queries, and wait for confirmation when requested.
  `SMOLVLA_TERMINATE_AFTER_STEPS` must cover the profiler's query budget.

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
./scripts/docker/run_isaac_headless_vla_stack.sh
# Or, for GUI: ./scripts/docker/run_isaac_gui_vla_rtx_stack.sh
PANDAVLA_STOP_SIDECAR=1 ./scripts/docker/stop_isaac_stack.sh
```

## Development and handoff

- Preserve user edits; use `scripts/lib/pandavla_shell.sh` for wrappers.
- Never commit outputs, datasets, checkpoints, captures, caches, or secrets.
- Keep paper manuscripts, figures, LaTeX sources, PDFs and review archives out
  of experiment commits/pushes. Local paper directories are ignored; preserve
  already tracked historical paper files without modifying or untracking them.
- Test the affected real boundary before calling new runtime/training behavior
  qualified. Existing hash-linked acceptance evidence can support a docs merge;
  documentation work does not require another experiment.
- Keep intent, realization, contact, and task outcomes distinct. Preserve failed
  attempts and frozen historical reports; remove stale instructions, not evidence.
- Source/config changes can invalidate historical resume manifests. Do not
  rewrite them to make a changed checkout appear identical.
- Repository skills live in `skills/`; installed user copies may lag. Current
  repository policy overrides historical skill examples.
- Reviewer ZIPs are opt-in, only when explicitly requested for the current task.
- When suggesting a next step, state it precisely and immediately restate it
  in simpler words.
