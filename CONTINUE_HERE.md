# Continue this investigation

Read AGENTS.md, README.md, CURRENT_STATE.md, [DGX goal](docs/DGX_PIPELINE_GOAL.md), [new evidence](diagnostics/dgx_limits_2026-11-04/README.md), [minimum 5090 plan](docs/MINIMUM_5090_PLAN.md), docs/ARCHITECTURE.md and the experiment program. The active task is engineering qualification, not a new research-direction search.

## Immediate next steps

1. Inspect active job records before relaunching. Local `outputs/builds/wmd-dgx-reference-20261104/result.json` reports a successful sealed reference image and stopped dedicated builder. Local `sealed-reference-cpu-01` passed the CPU import boundary; earlier full-config CPU imports exposed an upstream eager CUDA call. `docker-timeout-tree-01` passed owned-container cleanup. The 5090 job `outputs/jobs/native-model-build-20261104-01` timed out during dependency downloads and stopped its builder. Retry `native-model-build-20261104-02` also timed out at1800s just after dependencies completed; its builder stopped cleanly. Cached continuation `native-model-build-20261104-03` / `wmd-native-parity-20261104-retry02` is now exporting the image, bounded1800s; inspect its result/logs. Do not duplicate downloads/builds while it is running.
2. Keep DGX GPU0 excluded by UUID. Its anomalous utilization after the failed FP32 check needs administrator/health review. No reset is authorized. Do not repeat FP32 on another device. GPU1 has successfully run the corrected BF16 path; immediately check idleness before any further bounded test.
3. Input sensitivity has been compared in `evidence/input-sensitivity.json`: max command change0.02838 (gripper), arm coordinates≤0.002747, future-image MAE0.306–0.334 levels. This is a measured effect, not an accepted tolerance. Preserve strict failures.
4. Docker worker timeout/cleanup passed. Run CPU imports in the native image once built. The explicit reference-source copy is already prepared on5090. Follow the predeclared same-observation/native-versus-reference comparison. User authorization: use 5090 only while free; never stop another user's process. The last snapshot was 96% busy, so no GPU run has started there.
5. **Watcher stopped:** `parity-idle-window-20261104-01` failed closed on the failed retry01 build before any GPU stage. After retry02 succeeds, perform the CPU import check and arm a new uniquely named watcher against retry02. Stage IDs remain unused. Query live state before launching; do not duplicate watchers.
6. Seal/recheck the successful reference deployment on DGX after Docker/SIF conversion if needed; existing working SIF+read-only environment/source remains usable. Do not discard failures or claim a sealed build automatically reproduces model outputs.
7. Update the evidence ledger, current docs and the minimum 5090 decision after new measurements. Keep guarded fast-forward synchronization and exclusive job IDs. The goal remains active until the measured allocation question is resolved; successful engineering inference alone does not establish native equivalence or scientific readiness.

## Already completed; do not redo

The two-worker capacity check (`dgx-parallel-gpu1-01` / `dgx-parallel-gpu2-01`) passed. Candidate bytes/values match the serial bank exactly; measured aggregate warmed rate12.55/minute versus6.55/minute serial. Both healthy devices returned idle. See `evidence/parallel-capacity.json` and `parallel-job-records.json`; no need to rerun or allocate all eight GPUs.

Pinned source/assets and model files are present on all required hosts. DGX asset revalidation passed. BF16 full joint inference, cold/resident same-seed repeatability, second seed, actual action replay, legal artifact/scorer path, minimal 302KB transfer and Singularity process-tree cleanup have run. See the ledger for exact IDs/results. No credentials need retransmission.

The corrected simulator uses patches 0003/0004, retaining native shadows. Reference model uses 0001/0002/0005/0006 with Torch 2.7+CUDA 12.6, pinned BF16 and explicit initialization. Native numerical/behavioral parity is unqualified. Small initial image variations persist; repaired stationary and post-prefix images are exact in the tested fixture. Arbitrary restore remains unsupported.

All runtime outputs, weights, source copies and build caches remain ignored. Keep small reports/identities in `diagnostics/dgx_limits_2026-11-04/evidence`. Preserve original unpatched-source checkouts. No training, physical robot actuation, broad experiment sweep or changes to other projects.
