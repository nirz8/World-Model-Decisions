# DGX qualification plan — 4 November 2026

**Historical checkpoint:** later4 November DGX-first execution supersedes the allocation/next-step statements here. Full BF16 reference inference now runs on V100; native parity and scientific qualification remain open. Read [current state](../CURRENT_STATE.md), [minimum5090 plan](MINIMUM_5090_PLAN.md) and [new measurements](../diagnostics/dgx_limits_2026-11-04/README.md).

The user requested investigation of DGX suitability and supplied `/home/nsassy` and `/raid/users_data/nsassy`. They subsequently confirmed that direct use of an idle GPU for short checks is allowed. Preserve system Docker restrictions and use the existing SingularityCE 3.11.4 installation. No training, policy inference, research collection or multi-GPU campaign is allocated by this investigation.

## Decision before runtime checks

Assess DGX as an auxiliary simulator/scorer/CPU worker first. Keep the 5090 as the initial native Cosmos target. The pinned Cosmos code uses BF16 inputs and Transformer Engine RMSNorm even when attention can be switched to Torch. The pinned TE 2.2 and FlashAttention 2.7.3 supported GPU lists start at Ampere. V100 is Volta / SM70. This is evidence against an unchanged supported Cosmos deployment, not an executed full-model failure or proof that a separately validated port is impossible.

A simulator success would not establish complete kitchen replay or cross-host numerical parity. A generic CUDA success would not establish model kernel compatibility. Do not reduce precision/change attention or normalization silently to claim reproduction.

## Storage and preparation

Use `/raid/users_data/nsassy/World-Model-Decisions` for this checkout, images, cache, temporary builds and outputs. `/home/nsassy` remains the account home and SSH/configuration location. The observed home filesystem is the system ext4 volume (~439 GiB, ~189 GiB free); RAID is a separate ext4 volume (~7 TiB, ~3 TiB free). This supports the placement decision but does not establish IT quotas, backup coverage, retention or a home-storage prohibition. `quota -s` returned 1 with no output, leaving quota interpretation unresolved.

The isolated checkout was created at source commit 00d62e8d0f6778d54777f9686fb8c390ca43ff71. A tiny write/fsync/read/unlink storage check passed. Reuse the existing local core/simulator image exports rather than rebuild their dependencies. Verify transferred archive bytes, record Docker image identity, then record each generated SIF's own digest. Conversion can change image representation and entrypoint behavior; explicit commands avoid relying on translated entrypoints.

## Bounded stages

`diagnostics/dgx_2026-11-04/qualify_runtime.py` is a host-specific engineering diagnostic, not a production worker. Every invocation requires a unique run ID. It restricts CPU affinity to two cores, puts Singularity cache/temp on RAID, verifies image identities, uses the existing bounded foreground-process runner and preserves logs/results.

1. `build-core` and `build-sim`: convert two existing Docker archives locally on DGX, with 300-second bounds per conversion and no Docker socket or sudo.
2. `cpu`: run the 17 core and 13 candidate-record tests. Check read-only source, hidden host home/project paths, clean environment, no GPU devices and a separate loopback-only network namespace. Timeout 90 seconds.
3. `imports`: verify pinned RoboCasa/robosuite imports and controller composition. No kitchen construction. Timeout 120 seconds.
4. `render --gpu 0`: immediately recheck one selected device for idleness, expose NVIDIA libraries and the explicit read-only EGL vendor manifest, then run the existing MuJoCo geometry-motion/context-recreation/state-roundtrip probe. Timeout 60 seconds. No candidate rollout or model load.

No GPU reservation is implied by the immediate-idleness check; recheck before each later job. The container environment selects one device and MuJoCo EGL device. Singularity's `--nv` can expose other NVIDIA device nodes, so this is a trusted diagnostic's selection convention, not an administrator-enforced GPU partition.

## Required evidence and follow-up

Keep image/archive/SIF identities, exact commands, versions, output logs and stage status. Save failures and diagnose them before a bounded retry. A successful primitive renderer makes full RoboCasa reconstruction/render qualification the next step, not a completed scientific collector. Any later learned scorer needs its own model, dtype and dependency qualification; use a Volta-supported runtime rather than blindly upgrading to CUDA 13.

## Diagnosed first rendering failure

The first rendering run failed during EGL display initialization. A host/container library diagnostic found that `libnvidia-eglcore.so.580.178.04` loads on the host but fails in the container because `libnvidia-gpucomp.so.580.178.04` is absent. The installed Singularity nvliblist predates that dependency. The bounded retry adds only that host library as a read-only bind under `/opt/wmd-nvidia`, records its hash, and adds that location to the container library search path. No system driver or Singularity configuration is changed. Preserve the failed run and diagnostic; a successful retry will establish only the primitive-render boundary.

## Second boundary: exact image restoration

The gpucomp binding allowed the second probe to reach rendering, but the strict probe rejected a restored-image mismatch. The next bounded diagnostic compares first/second/third stationary frames, moved frames and restored/repeated frames across three fresh contexts. It records exact hashes, changed pixels, maximum/mean differences and physics-state error, with first-context PNGs. No tolerance is changed and this diagnostic cannot certify the original strict test. This separates first-frame initialization from stationary instability and restoration-specific error before deciding on any further repair.

The default-render diagnostic found zero physics-state error and only one-intensity-level RGB changes in at most 14 pixels (128×128 image), including between renders without any state change. This rules out interpreting the observed difference as a restoration-specific physics defect. One further controlled diagnostic disables OpenGL dithering before the first frame of each context, while retaining exact comparisons. This is a candidate explanation test, not a change to the production renderer or a loosened tolerance; retain either outcome.

## Closing result

All planned initial stages were attempted; see [executed evidence](../diagnostics/dgx_2026-11-04/README.md). Conversion, CPU isolation/tests and imports passed. Default strict rendering remains failed. The controlled dither-disabled test confirmed the setting was off, but one-level differences persisted in at most 14 pixels; disabling dithering is not a sufficient repair. Physics roundtrips remain exact. Stop this initial branch here with the cause/downstream significance unresolved and no tolerance change. The [assessment](DGX_WORKSTATION_ASSESSMENT.md) specifies the next bounded gate; full kitchen assets and Cosmos weights were not staged on DGX.
