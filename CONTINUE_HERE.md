# Continue this investigation

Read AGENTS.md, README.md, CURRENT_STATE.md, [DGX goal](docs/DGX_PIPELINE_GOAL.md), [new evidence](diagnostics/dgx_limits_2026-11-04/README.md), [minimum 5090 plan](docs/MINIMUM_5090_PLAN.md), docs/ARCHITECTURE.md and the experiment program. The active task is engineering qualification, not a new research-direction search.

## Immediate next steps

Goal pursuit is blocked on external5090 availability after three verified waits (latest14:04 UTC). The bounded remote watcher remains live independently. This is not a completion claim or cancellation of its authorized sequence. On resume, read current process/results before treating the historical occupancy as current.

1. Inspect the single live watcher `parity-idle-window-20261104-03` before doing anything else on5090. Its authoritative records are under `outputs/jobs/`; eventual summary is `outputs/parity-window-20261104-03.json`. Native build05 / `wmd-native-parity-20261104-retry04` succeeded and its owned builder stopped. `native-cpu-import-03` passed. No further build/import retry is needed. Prior failed attempts are preserved; do not confuse them with the live watcher.
2. Keep DGX GPU0 excluded by UUID. Its anomalous utilization after the failed FP32 check needs administrator/health review. No reset is authorized. Do not repeat FP32 on another device. GPU1 has successfully run the corrected BF16 path; immediately check idleness before any further bounded test.
3. Input sensitivity has been compared in `evidence/input-sensitivity.json`: max command change0.02838 (gripper), arm coordinates≤0.002747, future-image MAE0.306–0.334 levels. This is a measured effect, not an accepted tolerance. Preserve strict failures.
4. Await the predeclared operator/native/reference comparison on a free5090. Current stage IDs are `parity-operators-03`, `parity-native-bank-03`, `parity-reference-bank-03`. The watcher has passed its CPU gate and waits up to6h; each GPU stage is bounded300s and independently rechecks idleness. Never stop another user's process. Do not launch duplicate watchers or repeat used IDs. A sequence lock prevents concurrent watchers.
5. Once outputs exist, use `diagnostics/dgx_limits_2026-11-04/compare_model_banks.py --bank label=/path ... --output NEW_PATH` to compare native/reference banks and the DGX serial bank. It checks immutable candidate identity, reports action-coordinate/image/value differences and two-seed ordering, and does not infer behavioral equivalence. It was verified against the existing identical serial/concurrent banks. The local copies are in `outputs/bank-comparator-check-01/`. If a GPU stage fails, preserve the error and diagnose it before any new attempt.
6. Seal/recheck the successful reference deployment on DGX after Docker/SIF conversion if needed; existing working SIF+read-only environment/source remains usable. Do not discard failures or claim a sealed build automatically reproduces model outputs.
7. Update the evidence ledger, current docs and the minimum 5090 decision after new measurements. Keep guarded fast-forward synchronization and exclusive job IDs. The goal remains active until the measured allocation question is resolved; successful engineering inference alone does not establish native equivalence or scientific readiness.

## Already completed; do not redo

The two-worker capacity check (`dgx-parallel-gpu1-01` / `dgx-parallel-gpu2-01`) passed. Candidate bytes/values match the serial bank exactly; measured aggregate warmed rate12.55/minute versus6.55/minute serial. Both healthy devices returned idle. See `evidence/parallel-capacity.json` and `parallel-job-records.json`; no need to rerun or allocate all eight GPUs.

Pinned source/assets and model files are present on all required hosts. DGX asset revalidation passed. BF16 full joint inference, cold/resident same-seed repeatability, second seed, actual action replay, legal artifact/scorer path, minimal 302KB transfer and Singularity process-tree cleanup have run. See the ledger for exact IDs/results. No credentials need retransmission.

The corrected simulator uses patches 0003/0004, retaining native shadows. Reference model uses 0001/0002/0005/0006 with Torch 2.7+CUDA 12.6, pinned BF16 and explicit initialization. Native numerical/behavioral parity is unqualified. Small initial image variations persist; repaired stationary and post-prefix images are exact in the tested fixture. Arbitrary restore remains unsupported.

All runtime outputs, weights, source copies and build caches remain ignored. Keep small reports/identities in `diagnostics/dgx_limits_2026-11-04/evidence`. Preserve original unpatched-source checkouts. No training, physical robot actuation, broad experiment sweep or changes to other projects.
