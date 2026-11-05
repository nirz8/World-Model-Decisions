# DGX-first pipeline goal — 4 November 2026

Latest user instruction: 5090 access will be partial and occasional. Pursue implementation and tests until the DGX's practical limits and the smallest necessary 5090 stage are understood. This supersedes the earlier decision not to investigate a Cosmos port and the completed initial-assessment scope. A goal is active. No policy training, hardware actuation, broad research collection, system privilege changes or interference with others' jobs is implied.

## Required deliverable

For each pipeline stage, record executable implementation, measured correctness, latency/memory, container/source identity and remaining limitations. Separate a missing implementation from a hardware limit. Test a declared compatibility path before assigning a stage to the 5090. If full model execution can run on DGX, compare its semantics/numerics to the official path when a modern-GPU window is available; successful shape checks alone do not qualify a substituted kernel/dtype. State if the remaining minimum 5090 need is validation rather than routine execution.

1. Resolve or characterize primitive rendering under a predeclared setting comparison, then qualify one actual kitchen, camera/action contract and repeated fresh-process replay. Retain strict failures; no outcome-dependent tolerance changes.
2. Establish a Volta-capable Torch container, directly test FP32/FP16/BF16 arithmetic and SDPA at relevant sizes, then inspect the exact active Cosmos dependency path. Record unsupported native kernels separately from a tested Torch implementation.
3. Stage verified existing model assets only as needed. Implement any port as explicit patches against pinned source, with independent small mathematical checks, no changed weights and explicit precision/backend identity. Attempt one bounded joint sample and measure peak VRAM/time. Numerical/behavioral parity remains a separate gate.
4. Implement/test simulator-to-model artifact exchange, candidate replay, scoring/analysis interfaces and a basic legal-input scorer path on DGX. Use an engineering fixture, not a claimed E1 result or trained policy.
5. Exercise bounded job cleanup and the minimum batch-transfer interface for occasional 5090 use. Measure actual artifact sizes; distinguish fixed-bank inference from online continuation calls.

## Initial predeclarations

- Rendering: compare unchanged default versus disabling only MuJoCo scene shadows. Three fresh contexts per arm, 20 stationary frames, one moved frame and restored repeats. Save maximum/mean pixel changes and state error. This is a localization test, not adoption of a changed observation domain. No dithering change and no relaxed tolerance.
- Torch: prefer a version-pinned official PyTorch2.7 runtime image, record the registry digest before pulling, and measure actual compiled architectures. Use CUDA12.6 as the explicit Volta-compatible diagnostic profile; this differs from upstream CUDA12.8 and is not itself a Cosmos reproduction.
- One selected idle GPU initially, two CPU cores for build/import tooling, explicit per-job timeout, exclusive output IDs, RAID-only bulk data. Recheck idleness before every GPU launch. Keep Docker restrictions; use installed Singularity. No automatic all-eight-GPU job.
- Preserve all failures and do not escalate indefinitely around one boundary: after a diagnosed repair and control, either continue with an explicitly qualified profile or record the practical limitation and test the next independent stage.

The strongest objection is that porting a model can consume time while changing the scientific baseline. Kernel/dtype changes must be visible and independently checked. The reason to investigate now is the user's changed access constraint; the earlier support-table assessment remains evidence, not a measured impossibility.

Status: engineering execution is measured in the updates below; native equivalence and research collection remain unqualified. The5090 validation wait does not block independent DGX integration. See CURRENT_STATE.md and the dated diagnostics for current gates.

## First measured update

`dgx-shadow-01`: three default contexts still have one-level variations (up to35 pixels in the longer20-frame test), while three shadow-disabled contexts have exact stationary/restored RGB and exact physics. This localizes the observed primitive variability to shadow rendering in this configuration. It does not qualify changing the model observation domain. Proceed to kitchen construction and default-profile characterization; preserve both profiles and compare before adopting any change.

`dgx-torch-kernels-01`: Torch2.7.0+cu126 includes sm70 and successfully executed FP32/FP16/BF16 matmul, conv3d and SDPA. BF16 native support is false but emulated support true. These are small cold operation checks, not throughput benchmarks or full-model qualification. Try the declared reference operator path with BF16 first, preserving the original precision choice before considering FP32/FP16 alternatives.

Two measured preparation failures: the first Python-environment resolver rejected Megatron0.14's NumPy<2 metadata against pinned NumPy2.2.6; upstream pyproject explicitly overrides NumPy>=2. Reproduce that override by separately installing the pinned Megatron wheel without dependency resolution, allowing only that exact expected metadata conflict in pip-check. Preserve the failed environment and use a new v2 directory. The first kitchen construction failed because MJCFObject writes temporary XML beside read-only assets. Patch only temporary-file placement and make relative asset references absolute against the original folder; test exact constructed XML before retrying. Neither failure is GPU hardware evidence.

The repaired kitchen constructs and executes32 steps, but two native reconstructions have identical physics/proprio and different post-prefix RGB: all three views can collapse to one stale view. Initial images were distinct. Do not qualify these images. Source inspection finds the default mjviewer hard-reset branch replaces the sim without explicitly destroying its offscreen context; later garbage collection can free old GL resources after the new context exists. Predeclare a forced-GC/no-extra-render control, then test the minimal patch that destroys the old simulation before constructing the new one. Retain native shadows. Physics/controller comparisons must stay identical. This mechanism is an inference pending the control, not yet a proven diagnosis.

Python environment attempt2 failed while compiling the unused pynput/evdev keyboard dependency in a runtime-only image. Attempt3 omits keyboard input and pins headless OpenCV4.12.0.88 to the upstream lock (preventing a transitive OpenCV5 upgrade); no host compiler/package installation. Preserve failed directories.

Environment3 built and recorded only the expected NumPy metadata override, but the first model import exposed the GUI OpenCV wheel requiring unavailable libgthread. Both GUI/headless distributions write cv2; environment4 retains only pinned headless4.12.0.88. This removes the unused GUI dependency rather than binding arbitrary host libraries. The native simulator image is unchanged.

Fresh-process repaired kitchens (`dgx-kitchen-cleanup-01/02`) preserve the EGL context before/after forced garbage collection and after32 steps. Physics/proprio match exactly; all three post-prefix camera arrays match exactly and remain distinct. The second run's27 stationary comparisons are exact. Initial right-camera RGB still differs by one level in18 channels; strict initial RGB equality remains failed. This supports the context-lifecycle diagnosis without changing shadows. Arbitrary snapshot restoration and broader tasks remain unqualified.

Model environment4 builds. Its first import reaches an irrelevant simulator EGL import and fails before the model; explicit patch0005 moves simulator-only imports into their functions. No fake simulator or kernel package is substituted.

Full BF16 reference inference succeeds: two fresh jobs produce identical candidate NPZ SHA256, 32 actions, three224RGB futures and finite value; 9.64–9.65s generation,9.67GB allocated peak. Resident same-seed repetition is exact, warmed calls9.16s. One generated chunk replays all32 steps in1.25s after24.40s kitchen setup; success isfalse at this early boundary, not a full-policy failure.

The small initial rendering difference survives official JPEG preprocessing (90 channels,max2); strict conditioning equality remains failed. FP32 sensitivity control fails during VAE encoding with CUDA misaligned-address at14.46GB peak, not OOM. Inspecting the official evaluator also reveals our adapter omitted its initial set_seed_everywhere/deterministic setup; restore that exact setup and repeat the bounded control before interpreting a hardware limit. Preserve earlier successful BF16 outputs as the prior runtime profile.

Corrected official deterministic initialization succeeds on healthy GPU1, producing the same candidate NPZ SHA as the earlier profile. First generation9.72s, sampled whole-device peak10.714GB. GPU1 returns idle. The original tiny-image perturbation changes actions (maximum0.02838 in gripper command; arm coordinates≤0.002747), image MAE0.306–0.334 levels and value2.545e-5. No practical-equivalence criterion has been approved.

GPU0 is excluded by UUID after sustained99–100% utilization/no listed process/zero allocated memory following the FP32 error; zero reported ECC does not establish the cause. Do not reset or repeatFP32 on other devices. The planned retry never launched because the idle guard refused it.

A sealed reference Docker image builds in274.5s, with its dedicated2-CPU/8GiB builder stopped afterward. Docker worker failures exposed invalid mount syntax, missing passwd identity for arbitraryUID, then an upstream unusedUMT5 class default that invokesCUDA during full config import. Correct the first two; report CPU imports separately from GPU-dependent full config resolution. Docker timeout cleanup removed only its own container after7.16s.

Latest user permission:5090 may be used whenever free; never stop another user's process. A CPU-only native-image build is running there in a dedicated bounded builder. Its GPU remains busy in the latest snapshot; no GPU comparison has run.

The first native5090 Docker build timed out after1200s while downloading dependencies and stopped its own builder. Retry02 reuses that stopped2-CPU/8GiB builder, adds persistentUV cache, and has1800s execution limit. A single idle-window watcher is now armed (`parity-idle-window-20261104-01`): wait≤2100s for a successful image, then≤6h for idle windows, three declaredGPU stages≤300s each, fail-closed on any error. No5090 GPU execution has occurred at this checkpoint. It monitors foreign computePIDs and stops only its own immutable containerID if another job appears.

## Bounded capacity check, continuation

Predeclare two concurrent independent BF16 workers on idle GPU1 and GPU2, excludingGPU0. Each uses the already-tested three-call seed sequence195/195/196, unchanged input/checkpoint/profile, separate two-core CPU affinities and180s timeout. Compare candidate content hashes/values to the serial bank, same-seed repeats, overlapping generation intervals and per-worker latency. This measures two-worker concurrency only; no pooled VRAM, all-eight allocation, training or linear-scaling claim. Stop at this check rather than an unconstrained capacity sweep.

Two-worker capacity result: both bounded jobs succeed in66.6–67.1s including worker startup, with overlapping generation intervals. Candidate bytes and values exactly match the serial bank for all seeds. Four warmed calls span19.12s, aggregate12.55/minute versus6.55/minute serial in the earlier run. Peak Torch allocation9.67GB per process; healthy GPUs1/2 return idle. This is one observed pair, not an all-eight or batch-size qualification.

## Native preparation checkpoint, 13:58 UTC

Dependency downloads needed two bounded attempts; preserve both timeouts. The subsequent cached build succeeded. CPU checks then diagnosed an inaccessible Python installation and an unnecessary simulator import. Both repairs are isolated in the native Dockerfile; successful build05 is `wmd-native-parity-20261104-retry04`, image `sha256:20e0478ee2b79d4cd23b5d9b2db9c4bc7505fdf8f542f414a58e15621fa97909`. `native-cpu-import-03` passes. The builder is stopped. Exactly one live watcher (`parity-idle-window-20261104-03`) waits for idle5090; earlier watchers exited. No5090 GPU execution yet. Read `evidence/native-ready-and-watcher.json` for the checked timestamp and live process evidence; this paragraph does not establish later availability.

## Independent DGX deployment continuation,14:48 UTC

The user asks whether integration can continue while native5090 validation waits. Yes: sealed packaging, initial-conditioning reproducibility and the ordinary16-action coordinator remain independent tasks. The first sealed conversion rehashed the transferred pinned Docker archive, unpacked it, then reached its600s bound during final compression. Both owned converter/compressor processes stopped; no SIF or new GPU evidence resulted. Preserve `evidence/sealed-deployment-attempt1.json`. Keep the already-working mounted BF16 profile. A future compression repair needs a new bounded declaration/job ID, followed by actual CPU/model comparisons; do not assign packaging to5090 or infer native parity.

## 5 November bounded research-facing pilot completed

Latest user instruction explicitly authorized the [small pilot](DGX_RESEARCH_PILOT_2026-11-05.md). Full-task reference behavior is measured on three fixed starts:195 success381,196 no success500,197 success296. The originally audit-selected origin197 supports four exact-start candidate branches; both proposals succeed twice (296/296 and344/343 actions), providing no observed binary-success selection headroom. Actual candidate32 images differ across repetitions by one level, while recorded proprioception matches; full boundary physics is unknown and strict RGB qualification remains failed. A metadata-label fault stopped attempt01 before branch actions; preserved attempt02 changes only provenance, passes exact prediction controls and completes the bounded panel.27 CPU tests and command/timestamp/isolation checks pass; both used GPUs return idle. The5090 watcher expired without executing a GPU stage; sealing was not retried. See [executed report](../diagnostics/dgx_pilot_2026-11-05/README.md). No E1/novelty/native-equivalence claim or new autonomous collection campaign follows.
