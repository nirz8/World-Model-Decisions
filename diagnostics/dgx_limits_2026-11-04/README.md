# DGX pipeline limits — executed engineering evidence

Latest independent DGX continuation: sealed-image archive transfer/integrity passed, but the two-core conversion hit600s during compression. Both owned processes stopped; no SIF or new GPU evidence. See `evidence/sealed-deployment-attempt1.json`. Existing mounted BF16 execution remains usable. Native parity waits separately; it does not block all DGX integration.

Native preparation checkpoint: native image preparation and CPU imports now pass; one idle-only watcher03 is live. The5090 remains occupied and noGPU stage has run. See `evidence/native-ready-and-watcher.json`, preserved packaging/import failures, and `comparator-known-match.json`. The bank comparator is descriptive; native equivalence remains open.

4 November 2026. This follows the initial assessment in `../dgx_2026-11-04/`. The new user goal authorizes a bounded compatibility implementation and tests because RTX5090 access is occasional. No policy training or research campaign is represented here.

## What changed the allocation

Full Cosmos joint inference runs on one V100 with the declared BF16 Torch reference profile. It preserves checkpoint bytes, full32-action pairing, native preprocessing, denormalization and sampling schedule. Replacements for active TE RMSNorm/RoPE and attention are explicit; unused training/online-text/simulator imports are deferred. All loaded checkpoint keys match in the executed loader log. Native TE numerical/behavioral parity is **not** established.

| Check | Measured result |
|---|---|
| FP32/FP16/BF16 small matmul, conv3d and SDPA | All executed successfully; BF16 is not natively supported by V100 |
| Independent RMSNorm/RoPE mathematics | Passed declared dtype tolerances against independent NumPy/dense-rotation references; not fused-TE parity |
| Full BF16 joint inference, two cold runs | Identical candidate NPZ SHA;31.5–31.6s load,9.64–9.65s generation |
| Resident model, seeds195/195/196 | Same-seed actions/images/value exact; warmed calls9.16s; second seed changes actions |
| Official initialization corrected, GPU1 | Identical candidate bytes,9.72s generation,9.67GB Torch allocated peak,10.714GB sampled device peak |
| Actual candidate replay |32 steps in1.25s after24.40s reset, no earlydone; task success false at this short boundary |
| Read-only kitchen XML patch | Constructed XML exactly matches the original in the declared scaled-object test |
| Offscreen-context lifecycle patch | Forced-GC context stays current; three views remain distinct; tested physics and post-prefix images exact across processes |
| Initial rendering/preprocessing | Raw right view differs by1 in18 channels; official JPEG path differs by up to2 in90 channels; strict equality fails |
| Legal artifacts and scorer | Exact roundtrip/hash checks, private-field/corruption rejection; CPU image-change diagnostic and separately declared native-value score run |
| Minimal 5090 exchange |302,031bytes,0.97s including SSH; CPU-only receiver rehashes all four files |
| Singularity timeout |5.06s timeout;24 child heartbeats then stopped, no residual owned child found |
| Asset integrity | All four model files plus full pinned kitchen tree reverified on DGX |

Timings are serial, fixture-specific engineering measurements. GB means decimal bytes here. The Torch allocator excludes some device overhead; the0.2s sampled device peak can miss short spikes. No eight-device linear scaling or batch-size claim. Same-shape kernels passing did not predict all full-model paths: see FP32 below.

## Failure evidence preserved

Environment attempts1–4 expose, in order, the upstream Megatron/NumPy metadata override, unused evdev compilation, competing GUI/headless OpenCV wheels and simulator EGL imports. Reference imports then expose an unused Reason-model optimizer import. The final environment uses the upstream NumPy override and one pinned headless OpenCV wheel; no host packages, drivers or permissions changed. Primary source revisions are pinned in `configs/sources.lock.json`. The recorded freeze distinguishes inherited base-image packages from added packages.

The unpatched kitchen created stale camera views after garbage collection: all three observations could become copies of one view while physics/proprio remained exact. Patch0004 destroys the old simulation before replacing its offscreen context. The repaired control keeps native shadows and does not alter physics. It fixes the observed large corruption, while small initial-image differences remain. The separate primitive shadow-off diagnostic localized its one-level variation but was **not** adopted for model observations.

**FP32 is an unresolved failure, not an OOM:** `dgx-model-joint-fp32-01` fails with CUDA misaligned-address during VAE encoding at 14.46GB allocated peak. The initial asynchronous traceback cannot establish the first faulty kernel. Afterward GPU0 repeatedly reports99–100% utilization, zero memory and no listed compute process; ECC counts are zero. Cause is unresolved. An attempted follow-up was refused before launch by the idle guard. No reset was attempted. `configs/dgx-exclusions.json` excludes that UUID; do not repeat FP32 on another device. GPU1 independently succeeds on the known BF16 path and returns to idle.

Strict initial-image equality, native baseline equivalence, arbitrary snapshots, direct-policy competence and useful candidate opportunity remain open research-collection gates. Tiny rendering differences also change the model output slightly; compare the sensitivity artifacts before choosing a repeatability criterion. No criterion has been relaxed to obtain a pass.

## Evidence and reproduction

- `evidence/ledger.json`: collected job outcomes, exact runtime/environment identities, concise reports and preserved failure tails. Its collection timestamp is explicit; later supplemental records must not be inferred into it.
- `evidence/cleanup-comparison.json`: exact physics, initial/post-prefix image differences and stationary comparisons.
- `evidence/replay-comparison-02-03.json`: original corrupted-render control.
- `evidence/transfer-receipt.json`: actual sizes and destination hashes.
- `evidence/python-freeze.txt`: successful SIF/environment freeze; no secrets.

Raw jobs, arrays and previews remain ignored under `outputs/` locally and on DGX. Code in this directory reproduces each declared fixture; it is not a general research collector. `scripts/dgx_run.py` enforces selected-GPU idleness/exclusions, bounded jobs, explicit read-only source/model/artifact binds and no runtime network. The sealed reference Docker recipe is `docker/dgx-reference.Dockerfile`; GPU execution so far uses the base SIF plus read-only environment/source mounts. A successful Docker build alone does not qualify a different deployment.

Read [minimum5090 plan](../../docs/MINIMUM_5090_PLAN.md) and [active goal](../../docs/DGX_PIPELINE_GOAL.md) before running further checks. The user permits idle 5090 use and explicitly forbids stopping another user's process. No 5090 GPU comparison has run yet.

Later checkpoint: both seed195 and196 candidates were replayed for32 steps without earlydone. Native-value scoring selects195; both short-boundary success labels arefalse. This completes the engineering join, not a policy or selection-performance result (`evidence/engineering-bank.json`). All21 core/worker/bundle tests and13 candidate-record tests pass locally. The sealed CPU import boundary and two owned-container Docker timeout checks pass; full configuration import is separately GPU-dependent.

The reference Docker image SHA is recorded in `reference-docker-build.json`. The first native5090 build timed out during downloads with its builder stopped; a cached1800s retry and exactly one idle-only comparison watcher are active at this checkpoint. Consult rootCURRENT_STATE/CONTINUE before running anything.

Two-worker capacity: `evidence/parallel-capacity.json` and `parallel-job-records.json` establish overlapping GPU1/GPU2 execution, separate CPU affinities, exact candidate bytes/values versus the serial bank, and12.55 warmed calls/minute aggregate versus6.55 serial. Both devices return idle. No all-eight extrapolation or pooled-memory claim.
