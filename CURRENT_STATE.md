# Current state

**Latest user instruction, 4 November 2026: active DGX-first pipeline goal.** The 5090 will be available only partially and occasionally. Implement and test DGX limits, including a bounded Cosmos compatibility/port attempt, and establish the minimum necessary 5090 stage and why. This supersedes earlier “no port allocated”, “no autonomous goal”, and “keep 5090 as the default” statements below. Follow [DGX pipeline goal](docs/DGX_PIPELINE_GOAL.md). Use idle GPUs and bounded jobs; preserve shared-machine restrictions and all failed evidence. Model execution/engineering is now in scope; policy training and physical actuation remain outside it.


Updated 4 November 2026. **Latest completed work: DGX suitability investigation, including user-authorized short checks on an idle GPU.** The 5090's Docker access is user-verified, but its agreed GPU window remains unresolved. No autonomous goal is active. No policy training, large research sweep or physical robot work is allocated.

## Foundation and measured checks

Pinned Cosmos Policy, compatible RoboCasa and robosuite sources are fetched locally and on lab-5090; external checkouts remain clean. The owned CPU core, versioned semantic interfaces, configuration checks, explicit upstream patch, native simulator adapter and joint Cosmos adapter exist. Model and simulator dependencies remain isolated. The full collector/scorer transport is not implemented and `configs/qualification.json` remains unqualified.

Earlier local core/simulator images, controller parity, imports, BF16 arithmetic and strict primitive EGL lifecycle checks passed. These did not instantiate a kitchen or run Cosmos. The later host-job/asset stage passed all 30 core/candidate tests and Compose validation remotely after SSH disconnect. Four inference files (4.88 GB) and the original assembled kitchen tree (8.46 GB, 34,675 files) are checksum-verified locally and on the 5090. Do not substitute the newer archive set or repeat credential setup. See [integration evidence](diagnostics/integration_2026-11-03/README.md) and [preparation evidence](diagnostics/preparation_2026-11-03/README.md).

The source audit identifies controller state, RNG, observable caches and a task latch outside flat physics state. Fresh-process episode/prefix reconstruction remains the first full-environment procedure to qualify; arbitrary snapshot restoration is unsupported. Preserve paired full 32-action futures, distinguishing them from 16-step execution plus continuation and end-clamped targets.

## DGX result and allocation decision

The user supplied home `/home/nsassy`, data root `/raid/users_data/nsassy`, and confirmed direct idle-GPU use for short compatibility checks. Created the isolated project at `/raid/users_data/nsassy/World-Model-Decisions`, with images/cache/temp/outputs on RAID. Home-storage prohibition, quotas and backup policy were not established.

Existing Docker core/simulator images were converted to SIF using installed SingularityCE 3.11.4, preserving Docker restrictions. All 30 CPU tests and launch-isolation checks passed; simulator imports/controller composition passed. Only GPU0 was selected after immediate idle checks. A missing NVIDIA driver dependency was fixed with an explicit project-local read-only bind, enabling actual V100 rendering. No system configuration changed.

**Strict render repeatability remains failed:** physics state restored exactly, while stationary/restored RGB comparisons differed by at most one intensity level in at most 14 pixels of 128×128. Disabling dithering did not fix it. Tolerances were not relaxed. Full kitchen/replay and cross-host parity remain unqualified. No model weights or kitchen assets were copied to DGX.

Retain DGX for tested CPU components and prospective simulator/scorer work. Keep 5090 as the native Cosmos target: the pinned BF16/Transformer Engine/FlashAttention stack is outside documented V100 support. This is source/support evidence, not an executed full-model failure or proof a port is impossible. See [DGX assessment](docs/DGX_WORKSTATION_ASSESSMENT.md), [executed evidence](diagnostics/dgx_2026-11-04/README.md) and [source audit](diagnostics/dgx_2026-11-04/source-audit.json).

## Access and next action

Fresh key-only SSH works for nsassy on lab-dgx and nirsassy on lab-5090/lab-amd without old master sockets. Reboot/key-agent lifetime remains unqualified. The 5090 checkout is `/home/nirsassy/SAIL/World-Model-Decisions`, UID/GID 1006. The previous GPU snapshot was heavily occupied; free VRAM alone does not authorize concurrent inference. AMD Docker setup remains deferred and its runtime unqualified. See [access guide](docs/UNATTENDED_ACCESS.md), [5090 status](docs/REMOTE_RUNTIME.md) and [AMD assessment](docs/AMD_WORKSTATION_ASSESSMENT.md).

The initial DGX assessment is complete. The next DGX simulator step is a bounded, predeclared rendering investigation before pinned kitchen staging and reconstruction checks; if unresolved, use DGX for CPU work and qualify rendering on 5090. Separately, once the 5090 GPU window is available, follow [NEXT_RUNTIME_STAGE.md](docs/NEXT_RUNTIME_STAGE.md) for model kernel qualification and one serial joint prediction. Unattended container timeout cleanup still needs qualification; the host runner owns foreground process groups only.

No Cosmos inference, kitchen rollout, training, physical robot experiment or PandaSim migration has occurred. Scientific prior overlap and the positive JEPA/DINO 36/36 evidence remain unchanged. These are engineering checks, not a method or a research result.
