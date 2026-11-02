# Evaluation Quickstart

## Choose the exact checkpoint and experiment

Freeze checkpoint hashes, label semantics, scene identities, inference seeds,
query budget, executor/horizon, drive profile, and scoring version before a
comparison. Wire shape h4 does not select execute horizon. Corrected transitions
use row-by-row controls; planned-path policies may use fixed spatial targets or
qualified coherent waypoint execution. Final-pose collapse is a different
diagnostic, not an alias for coherent execution.

The latest full-task comparison used coherent e4 on the same warm-start
seed-20260818 40K checkpoint and original 32 scenes × three inference bases as
the e3 reference. See [results](/home/nir-sassy/SAIL/PandaSim/docs/v5_coherent_e4_original96.md) and
[current state](current_research_state.md). Do not silently change another
experiment's horizon, checkpoint, or success criteria to match it. Older
[V6-I](/home/nir-sassy/SAIL/PandaSim/docs/v6i_corrected_xy_grounding_pilot.md) plans are historical, not generic
matrix-launch instructions.

Use `panda_eval` to compare VLA policies with the same trial spec. The evaluator
assumes the Isaac/ROS stack and policy sidecar are already running. Gazebo can
still be selected for fallback regression when a spec/plugin depends on it.

Normal policy-quality evaluation and teacher correction from an already
trusted recovery boundary use monitor-only runtime safety. Recovery mining and
error-state extraction require protected runtime safety.
The stack must expose healthy `runtime_safety/*` services, PhysX contact
telemetry, and—in protected mode—`robot_api/stop_motion`. Missing telemetry makes the trial setup
invalid rather than converting it into a policy or executor failure. See
[`runtime_safety_and_causal_attribution.md`](/home/nir-sassy/SAIL/PandaSim/docs/runtime_safety_and_causal_attribution.md).
Every live-policy setup also reads the active sidecar `/health` endpoint
and records its exact model path and payload hash. A stale local model-path
environment variable is not accepted as run provenance.

For normal simulator policy evaluation, set
`runtime.runtime_safety_mode` in the eval spec and launch the stack with the
matching `PANDAVLA_RUNTIME_SAFETY_MODE`:

```json
{
  "runtime": {
    "runtime_safety_mode": "monitor_only"
  }
}
```

Monitor-only keeps complete physics/causal logging but never blocks or
emergency-stops. Its current artifacts are labelled
`unrestricted_diagnostic`; these are the normal unrestricted task-quality
results, and they are ineligible for recovery. It also makes no
safety-owned MoveIt planning-scene or synthetic collider changes. `off`
provides no causal evidence and should not be used when monitor-only is
available.

Monitor-only learned-policy profiling also defaults to measured-progress
continuation for the Robot API's ordinary final-joint-tolerance warning. A
continued warning is not erased: reports include the total recognized count,
continued count, terminal count, and number of affected rollouts. It requires
at least 2 mm measured TCP motion; the controller replaces the stale target
with a hold. A queued gripper transition can still execute before the next
fresh observation. Do not describe continuation as unconditional immediate
re-query. Use `--no-continue-soft-execution-failures` for the
strict paired control. Protected mode always remains strict.

For full pick-and-place evaluation, the physical completion scorer is the
top-level source of truth. A run that releases stably inside the target and
retreats is a task success even if it recovered from an earlier tolerance
warning; that warning remains a separate executor diagnostic. Use common-frame
TCP/block geometry (`pandavla_full_pick_place_panda_base_retreat_v2`), and
report the 5 mm-inset and zero-extra-inset scores separately. Count execution
failures from raw step evidence, not from the final task label. Report horizon
positions of predicted and physically executed close/open events separately.

Qualify the changed real boundary before a large matrix, using existing
hash-linked acceptance evidence for unchanged paths. Do not launch every old
training or protected-teacher smoke for an unrelated evaluation/docs change.
The [safety guide](/home/nir-sassy/SAIL/PandaSim/docs/runtime_safety_and_causal_attribution.md) lists targeted
contact/mode tests; [persistent evaluation](persistent_isaac_evaluation.md)
defines reset and seed parity tests.

## Run A Generic Eval

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash

ros2 run panda_eval pandavla_eval_policy \
  --config configs/eval/generic_vla_smoke.json \
  --run-label smolvla-base \
  --output-dir outputs/eval
```

Results are written to:

```text
outputs/eval/<run-label>-<timestamp>/
  run_manifest.json
  events.jsonl
  trials.jsonl
  summary.json
  summary.md
```

Instrumented protected and monitor-only rollouts additionally write `physical_contacts.jsonl`,
`runtime_events.jsonl`, `motion_intents.jsonl`, `causal_timeline.json`,
`causal_summary.json`, `recovery_candidates.jsonl`, and
`runtime_health_manifest.json`. A protected terminal causal event ends the
trial; monitor-only instead records the counterfactual would-stop root and
continues to the normal task, user, or executor termination.

Recovery/start-pose and trace-restore motion occur inside the protected
episode. A terminal setup contact produces zero policy queries and an
ineligible recovery record unless a complete earlier query boundary exists.

The summary separates three layers:

- `probe_contract`: the policy returned a valid action payload.
- `rollout_execution`: the stack accepted and executed the policy loop.
- `rollout_task`: rollout plus semantic success checks passed.

Use `rollout_task` as the headline score for task performance. Probe and
execution scores are plumbing diagnostics.

## Mock Smoke Test

This starts a mock SmolVLA sidecar and headless stack, runs the evaluator, and
checks the artifact files:

```bash
./scripts/test/test_eval_mock_smoke.sh
```

## Specs

- `configs/eval/generic_vla_smoke.json`: minimal probe + rollout check.
- `configs/eval/phase3_cube_baseline.json`: cube-focused trials using semantic
  plugins for end-effector-to-cube reach and cube lift delta.
- `configs/eval/phase3_cube_v2_reach.json`: v2 multiview/chunk reach check
  using `vla/query_action_sequence`.

Spec fields:

- `modes`: `probe`, `rollout`, or both.
- `runtime`: ROS names, policy id, health URL, and timeouts.
- `plugins`: reusable setup/check aliases.
- `trials`: instructions, max policy steps, setup steps, and success checks.

Keep the core evaluator generic. Put task-specific setup and success logic in
plugins or config.

## V2 Notes

For v2 acceptance, launch the stack with `vla_contract_version:=v2` and the
three VLA cameras enabled. The current configs use neutral simulator object-pose
plugins. If the fallback Gazebo stack uses an isolated `GZ_PARTITION`, export
that same partition before running the evaluator so Gazebo transport can see the
world:

```bash
export ROS_DOMAIN_ID=122
export GZ_PARTITION=pandavla_v2_accept_$USER_<suffix>

ros2 run panda_eval pandavla_eval_policy \
  --config configs/eval/phase3_cube_v2_reach.json \
  --run-label smolvla-v2-reach \
  --output-dir outputs/eval
```

The v2 summary reports predicted and executed horizons. With the mock sidecar,
`rollout_execution` should pass, while semantic `rollout_task` may fail because
the mock policy is not task-solving.

For deep diagnosis of one current disassembly/V5 rollout, use the disassembly
profiler instead of the generic evaluator:

```bash
./scripts/docker/run_isaac_disassembly_profiler.sh
```

The profiler writes stepwise action/state/TCP/contact-gate artifacts under
`outputs/profiles/disassembly_vla/`.

For large serial capability panels, the qualified persistent evaluator may
reuse one fixed Isaac/model stack across several cells. It still creates a
fresh profiler process and runs the full Ready/gripper/scene/start verification
for every cell. Model hot swapping and parallel Isaac stacks are not allowed.
The fresh wrapper above remains the reference and rollback. Before relying on
persistence after relevant runtime changes, rerun:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
python3 scripts/eval/run_v5_persistent_isaac_parity.py \
  --config configs/eval/v5_persistent_isaac_parity.json
```

See [`persistent_isaac_evaluation.md`](persistent_isaac_evaluation.md) for the
exact model/seed/history/reset attestations and real A→B→A result. Experiment
runners should use `PersistentIsaacSession`; do not invoke its internal
`persistent_start` or `persistent_reuse` wrapper modes by hand.

Finish every real evaluation with:

```bash
PANDAVLA_STOP_SIDECAR=1 ./scripts/docker/stop_isaac_stack.sh
docker ps --format '{{.Names}}' | grep -E 'pandasim-(isaac|smolvla|xvla)'
```

The second command must print nothing.
