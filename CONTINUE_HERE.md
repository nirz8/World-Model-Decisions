# Continue this investigation

Read AGENTS.md, README.md, CURRENT_STATE.md, [DGX goal](docs/DGX_PIPELINE_GOAL.md), [new evidence](diagnostics/dgx_limits_2026-11-04/README.md), [minimum 5090 plan](docs/MINIMUM_5090_PLAN.md), docs/ARCHITECTURE.md and the experiment program. The active task is engineering qualification, not a new research-direction search.

## Immediate next steps

1. Inspect active job records before relaunching. Local `outputs/builds/wmd-dgx-reference-20261104/result.json` reports a successful sealed reference image and stopped dedicated builder. Local `sealed-reference-cpu-01` passed the CPU import boundary; earlier full-config CPU imports exposed an upstream eager CUDA call. `docker-timeout-tree-01` passed owned-container cleanup. The 5090 job `outputs/jobs/native-model-build-20261104-01` runs a bounded CPU-only native Docker build; inspect its result/logs. Do not duplicate downloads/builds while it is running.
2. Keep DGX GPU0 excluded by UUID. Its anomalous utilization after the failed FP32 check needs administrator/health review. No reset is authorized. Do not repeat FP32 on another device. GPU1 has successfully run the corrected BF16 path; immediately check idleness before any further bounded test.
3. Inspect and compare `dgx-model-input-sensitivity-01` against `dgx-model-joint-bf16-deterministic-01`. This tests the measured tiny image variation; preserve nonzero differences and do not retroactively relax qualification.
4. Docker worker timeout/cleanup passed. Run CPU imports in the native image once built. Prepare the explicit reference-source copy for 5090. Follow the predeclared same-observation/native-versus-reference comparison. User authorization: use5090 only while free; never stop another user's process. The last snapshot was96% busy, so no GPU run has started there.
5. Seal/recheck the successful reference deployment on DGX after Docker/SIF conversion if needed; existing working SIF+read-only environment/source remains usable. Do not discard failures or claim a sealed build automatically reproduces model outputs.
6. Update the evidence ledger, current docs and the minimum 5090 decision after new measurements. Keep guarded fast-forward synchronization and exclusive job IDs. The goal remains active until the measured allocation question is resolved; successful engineering inference alone does not establish native equivalence or scientific readiness.

## Already completed; do not redo

Pinned source/assets and model files are present on all required hosts. DGX asset revalidation passed. BF16 full joint inference, cold/resident same-seed repeatability, second seed, actual action replay, legal artifact/scorer path, minimal302KB transfer and Singularity process-tree cleanup have run. See the ledger for exact IDs/results. No credentials need retransmission.

The corrected simulator uses patches0003/0004, retaining native shadows. Reference model uses0001/0002/0005/0006 with Torch2.7+CUDA12.6, pinned BF16 and explicit initialization. Native numerical/behavioral parity is unqualified. Small initial image variations persist; repaired stationary and post-prefix images are exact in the tested fixture. Arbitrary restore remains unsupported.

All runtime outputs, weights, source copies and build caches remain ignored. Keep small reports/identities in `diagnostics/dgx_limits_2026-11-04/evidence`. Preserve original unpatched-source checkouts. No training, physical robot actuation, broad experiment sweep or changes to other projects.
