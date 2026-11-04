# Current state

Updated 4 November 2026. **DGX integration can continue while native-baseline validation waits for an idle RTX5090 window.** The objective remains to establish DGX pipeline limits and minimize occasional RTX5090 use. The user permits direct use of idle DGX GPUs and, most recently, idle 5090 use. Never stop another user's process. Recheck immediately before each GPU job. No training, physical actuation or broad research collection is allocated.

The earlier support-table-only conclusion is superseded by execution: **Cosmos joint inference works on a single V100 through an explicit BF16 Torch reference profile.** Keep native-baseline equivalence unqualified. See [DGX goal and progress](docs/DGX_PIPELINE_GOAL.md), [measured evidence](diagnostics/dgx_limits_2026-11-04/README.md) and [minimum 5090 plan](docs/MINIMUM_5090_PLAN.md).

## Measured pipeline

- All four model files and the complete pinned kitchen tree are rehashed on DGX. Clean upstream revisions remain intact; changes are explicit patches in isolated source copies.
- One fixed RoboCasa kitchen constructs in24–26s. Native camera settings are retained. A read-only XML placement patch and an offscreen-context cleanup patch resolve two concrete failures.
- Fresh-process physics/proprio repeat exactly. Repaired post-prefix RGB repeats exactly and all three views remain distinct. Initial right-camera RGB differs by one level in18 channels; after official preprocessing the difference is90 channels,max2. Strict initial image/conditioning equality remains failed.
- Full32-action / three224RGB-future / value inference: about 31 s cold load and9.6–9.7s first generation,9.16s warmed generation. Torch peak allocated9.67GB; sampled whole-device peak10.714GB. These are single-candidate measurements, not a batch-size or eight-GPU throughput claim.
- Two concurrent BF16 replicas on GPU1/GPU2 passed with exact candidate bytes/values versus the serial bank. Measured aggregate warmed rate12.55 calls/minute versus6.55 serial; separate two-core affinities. This is one concurrent pair, not all-eight scaling.
- Same-seed outputs repeat byte-for-byte across cold runs, resident repetitions and GPU0/GPU1, including the corrected official deterministic initialization. A second seed yields distinct actions.
- One generated32-action chunk replays in1.25s after24.40s reset. It has not completed the task by that boundary; this is not a full-policy evaluation.
- Legal observation/candidate artifacts, CPU diagnostic scorer and native-value arm work. The image-change diagnostic is not a task-utility method. CPU-only transfer to 5090 verified302,031bytes for one observation plus one paired candidate. No outcome labels/private simulator state are transferred.
- Singularity timeout cleanup stopped an owned SIGTERM-ignoring child. A dedicated CPU-limited Docker build sealed the reference image; CPU imports and Docker owned-container timeout cleanup passed. Full configuration import eagerly calls CUDA upstream and is separately GPU-dependent.

## Actual failures and unresolved gates

At14:04 UTC, three consecutive goal turns verified the native-parity blocker: the5090 is occupied and the required native/reference comparison cannot run. At that checkpoint goal pursuit was marked blocked, not complete. The user subsequently asked about continuing DGX integration; sealed deployment qualification is independent. Its first conversion attempt is now recorded separately below. The already-authorized bounded watcher remains live and may run automatically within its existing six-hour limit. No process was stopped and no duplicate job was launched. See evidence/idle-window-blocked-audit.json under the dated diagnostics. On resume, inspect its existing results before starting anything.

**DGX GPU0 excluded:** after the FP32 sensitivity control failed with CUDA misaligned-address during VAE encoding, GPU0 repeatedly reported 99–100% utilization with no listed compute process and zero allocated memory. Reported ECC counts were zero. Cause is unresolved. No reset or administrator action was attempted. The UUID exclusion is enforced in `configs/dgx-exclusions.json`. Do not repeat FP32 on other GPUs. GPU1 completed the known BF16 path and returned to idle.

The reference profile replaces active TE RMSNorm/RoPE and attention with explicit mathematical/Torch operations, preserving weights, action denormalization, image preprocessing and sampling schedule. Small independent operator checks pass; native TE/full-model parity and policy competence do not yet. The early adapter omitted the official initialization flags; this was repaired and the corrected BF16 run produced the identical candidate bytes. Preserve both provenance records.

**Independent DGX deployment work:** the launcher now supports the pinned sealed reference image without mounting an external model source/Python environment. The Docker archive transferred and passed its hash check. The first two-core SIF conversion reached its600s limit during final compression (601.02s including cleanup); no SIF or identity was produced, and both owned converter/compressor processes are absent afterward. No GPU test ran in this attempt. Preserve `evidence/sealed-deployment-attempt1.json`. The existing base-SIF plus read-only environment/source deployment remains usable. Sealing, strict initial-observation reproducibility and an ordinary16-action/replanning coordinator are independent DGX integration tasks; they do not require waiting for native5090 parity.

The native 5090 image is built and its unprivileged CPU import check passes (10.10s). Build preparation used no GPU; the dedicated builder stopped cleanly. Two measured packaging faults were repaired: Python now resides under `/opt/python`, and import-only patch0005 separates unused simulator imports. Active native kernels and weights are unchanged. Exact image ID: `sha256:20e0478ee2b79d4cd23b5d9b2db9c4bc7505fdf8f542f414a58e15621fa97909`.

Exactly one watcher, `parity-idle-window-20261104-03`, is live after its successful CPU gate. It waits at most six hours for two idle snapshots 30s apart, then runs operator/native-bank/reference-bank stages, each bounded 300s. Attempt01 stopped on the build timeout; attempt02 stopped on the simulator-import error. Their evidence is preserved. The latest 5090 readings are94–97% busy with15,367MiB allocated, so **no5090 GPU test has run**. The worker stops only its own container if another job appears.

`configs/qualification.json` remains unqualified. Full task coverage, candidate opportunity, arbitrary snapshots, learned evaluator fitting, scaling beyond two workers, native-baseline equivalence and real robot use remain untested. These engineering results do not establish the research hypothesis.

## Locations

Work here: `/home/nir-sassy/SAIL/World-Model-Decisions`; DGX: `/raid/users_data/nsassy/World-Model-Decisions` as nsassy/1005; 5090: `/home/nirsassy/SAIL/World-Model-Decisions` as nirsassy/1006. Bulk DGX data stay on RAID; Docker restrictions remain intact. Fresh key SSH works. No credentials are in Git. AMD setup is deferred. Preserve the research-discovery, PandaSim and old transfer projects.
