# Persistent Isaac Evaluation Sessions

Status: real reference-parity qualified on 2026-08-20 for serial,
`monitor_only`, per-checkpoint evaluation. The fresh-per-rollout wrapper remains
the default and the rollback.

## What changed

The reference evaluator starts a new SmolVLA sidecar and a new Isaac stack for
every rollout. This is deliberately simple and remains callable through:

```bash
./scripts/docker/run_isaac_disassembly_profiler.sh ...
```

The qualified persistent path removes only repeated process startup. One fixed
checkpoint and one fixed stack configuration serve several cells serially.
Every cell still launches a new profiler process and uses the reference
profiler's normal lifecycle:

1. send the robot to Ready and open the gripper;
2. restore the exact frozen scene and start geometry;
3. verify measured robot/start/object state;
4. start a new runtime-safety episode and causal store;
5. start V5 history at query 0 with zero previous action/event and open latch;
6. run the normal planner → robot-API → Isaac execution path;
7. finish and hash the rollout artifacts.

Object pose restoration zeroes PhysX linear and angular velocity. The new
profiler process starts with empty camera/state caches. Unique nanosecond goal
IDs and microsecond run-directory names prevent history or artifact collisions.

The 2026-09-09 [runtime panel](/home/nir-sassy/SAIL/PandaSim/docs/v5_paper_runtime_evidence.md) exposed a gap:
a requested block reset could fail while the tray/zone setters succeeded.
For full-task explicit radial cells, the profiler now verifies two fresh
source-stamped snapshots after reset and again immediately before query 0.
Measured block/tray/zone XY must match within 2 mm per axis. A new timestamp
cannot validate an object retained only in an older cache snapshot. Requested
spawn Z is not confused with the settled observed Z.

A failed check writes `setup_integrity.json` and exits before inference;
the runner preserves the attempt and retries with fresh infrastructure within
its frozen allowance. Seven setup attempts were invalid in that completed
panel, but all 192 scored identities were valid. The original post-query bad
reset is explicitly quarantined, not silently retried as a valid policy
failure. Original and repaired execution hashes remain distinct. Matched
scene/noise seeds do not imply bit-identical measured state or RGB inputs.

The persistent session owns the existing host-wide Isaac lock for its complete
lifetime. It starts through the same `--force-recreate` branch used by the
reference wrapper, reuses only after exact sidecar model-health validation, and
always calls the standard full-stack stop wrapper in `finally`.

## Seed and model isolation

A sidecar process cannot receive a different environment variable after it has
started. Persistent evaluation therefore carries the exact uint63 seed in each
V5 request. Because `ObservationPlaceholder` stores float64 values, the seed is
encoded losslessly as 31-bit high and 32-bit low limbs. The adapter reconstructs
the integer and forwards it through the existing internal
`inference_options.sampling_seed` field.

Before any predicted motion executes, every persistent query must attest:

- the exact expected `seed_base + query_index`;
- `sampling_seed_source=request`;
- deterministic sampling;
- a valid diffusion-noise SHA256.

The stack identity hashes all long-lived settings, including the model path,
contract, horizons, chunk executor, planner, drive/settling settings, and VLA
backend. A changed model or stack setting hard-fails the session. Model hot
swapping is not supported; finish one policy batch, clean up, and start a new
session for the next checkpoint.

## Real parity evidence

The frozen parity test used B2/O3 40K seed `20260818`, coherent fixed e3, and
the same extended-XY `+X`, `-X`, `+X` cells. It ran the sequence once with a
full restart before each rollout and once inside one persistent session.

```text
fresh:      3/3 hold-through-lift
persistent: 3/3 hold-through-lift
all six:    exact expected model, scene/cell identity, history reset, and seeds
noise:      exact hash equality on every overlapping query
TCP setup:  0.11-0.25 mm fresh-vs-persistent difference
joints:     at most 0.00150 rad difference
block:      below 0.0001 mm difference
gripper:    exact
row-0 event: identical in all pairs
cleanup:    no Isaac, SmolVLA, or X-VLA container remained
```

Independent rendered image bytes were not identical; that parity control did
not isolate whether physics, rendering, or capture timing caused the difference.
Row-0 normalized actions differed by at most 0.0206;
the reference `A` repeat also required 11 versus 12 queries, so byte-identical
policy trajectories are not claimed. Requested geometry, model, diffusion
noise, event decision, execution path and task outcome matched; initial measured
state was within the reported tolerances, not bit-identical. Equal noise hashes
never attest identical observations.

Total wall time fell from 289.8 seconds to 225.5 seconds (22.2%). The first
persistent rollout still paid startup cost; the two reuse rollouts averaged
68.4 seconds versus the 96.6-second fresh mean, about 29% faster. This is useful
but intentionally less aggressive than running two competing Isaac stacks.

Durable ignored evidence:

```text
outputs/analysis/v5_persistent_isaac_parity_20260820/
  freeze_manifest.json
  persistent_session_manifest.json
  results.json
  decision.json
```

## Usage rules

- `fresh_per_rollout` remains the default for ordinary wrappers and the
  reference for troubleshooting.
- Persistent mode is opt-in and currently limited to serial `monitor_only`
  evaluation with one checkpoint per session.
- Do not run two Isaac stacks in parallel on this machine. They would share one
  undersized GPU, ROS domain/topics, Compose names, sidecar ports, and cleanup
  commands.
- Do not hot-swap checkpoints. Group cells by policy, close the session, verify
  cleanup, then start the next policy session.
- On a session, writer, telemetry, summary, model-health, seed, or cleanup
  failure, invalidate that attempt and restart from the last durable cell. Do
  not silently fall back mid-rollout or count the attempt as a policy failure.
- Use `scripts/eval/persistent_isaac_session.py` from an experiment runner; do
  not call `persistent_start` or `persistent_reuse` lifecycle modes manually.
- A capability program may enable persistence only while its frozen parity
  decision remains hash-valid for the relevant runtime implementation.

`run_v5_chunk_execution_control.py` keeps `fresh_per_rollout` as its default.
An experiment opts in through
`phase1_chunk_control.policy_execution.strategy=persistent_per_checkpoint`
and pins the successful real parity `decision.json` plus its SHA256. The
runner opens one session per mode/checkpoint, validates request-local sampling
for every query, stops the complete stack before the next checkpoint, and
records every closed session manifest in `policy_summary.json`.

Run the bounded parity control with:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
python3 scripts/eval/run_v5_persistent_isaac_parity.py \
  --config configs/eval/v5_persistent_isaac_parity.json
```

The parity output explicitly records that parallel stacks and model hot swaps
remain disabled.
