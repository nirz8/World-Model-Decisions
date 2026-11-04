# DGX fit and execution decision — 4 November 2026

**Historical checkpoint:** later4 November DGX-first execution supersedes the allocation/next-step statements here. Full BF16 reference inference now runs on V100; native parity and scientific qualification remain open. Read [current state](../CURRENT_STATE.md), [minimum5090 plan](MINIMUM_5090_PLAN.md) and [new measurements](../diagnostics/dgx_limits_2026-11-04/README.md).

**Use DGX as an auxiliary CPU and prospective simulator/scorer worker. Keep the RTX5090 as the first native Cosmos target.** Docker-group access is not required for the tested container route: the existing SingularityCE 3.11.4 installation successfully ran images converted from our Docker builds. The simulator can render on V100, but exact-image repeatability remains unqualified. The current Cosmos stack is outside the pinned optimized libraries' documented V100 support, not a verified model deployment here.

## Capability and evidence

| Role | Current evidence | Decision |
|---|---|---|
| CPU coordination, records and analysis | 30 tests and launch-isolation checks passed in core SIF | Usable for these tested components |
| RoboCasa simulator | Imports/controller composition passed; real V100 primitive rendering works after an explicit driver-library bind | Promising; resolve/characterize pixel repeatability, then qualify full kitchen/replay |
| Learned outcome scorer | No model/runtime tested | Conditional; choose a Volta-supported runtime and qualify the specific scorer |
| Unchanged Cosmos Policy | Pinned BF16/TE/FA stack has architecture mismatch by source/support audit | Retain 5090; do not spend the first experiment budget on a V100 port |
| Distributed or eight-GPU execution | Not tested; no scheduler added | No allocation from this assessment |

The user confirmed direct use of an idle GPU for short compatibility checks. Only physical GPU0 was selected, after rechecking idleness each time. This is not a future reservation or authorization for a campaign. Singularity `--nv` can expose other device nodes; CUDA/MuJoCo device selection in this trusted diagnostic is not an enforced GPU partition. See the [executed record](../diagnostics/dgx_2026-11-04/README.md).

## Why the V100 is not our default Cosmos target

V100 is Volta, compute capability 7.0. The pinned Transformer Engine 2.2 overview lists optimized FP16/BF16 support starting at Ampere; FlashAttention 2.7.3 likewise lists Ampere/Ada/Hopper for its CUDA path. These support statements exclude the DGX's architecture from the documented native stack. [NVIDIA GPU table](https://developer.nvidia.com/cuda/gpus/legacy), [Transformer Engine 2.2](https://raw.githubusercontent.com/NVIDIA/TransformerEngine/v2.2/README.rst), [FlashAttention 2.7.3](https://github.com/Dao-AILab/flash-attention/tree/v2.7.3).

The inspected Cosmos revision uses inherited BF16 model precision and explicit BF16 conditioning tensors. Switching attention to Torch does not remove Transformer Engine q/k normalization dependencies. A port would need explicit dtype/kernel substitutions, numerical comparison and runtime validation. It is possible in principle, but is a separate engineering project and may change speed and predictions. Source paths, spans and hashes are in the [reading ledger](../diagnostics/dgx_2026-11-04/source-audit.json).

This is a source-supported deployment decision, not an observed full-model crash. No Cosmos load or standalone pinned Torch2.7 test ran on DGX. Do not generalize the later Torch2.11 CUDA12.8 Volta-support removal to all older wheels. [PyTorch maintainer release notice](https://dev-discuss.pytorch.org/t/dropping-volta-support-from-cuda-12-8-binaries-for-release-2-11/3290).

## Storage decision

Use `/raid/users_data/nsassy/World-Model-Decisions` for the checkout and its `containers/`, `cache/`, `tmp/`, `models/`, `data/` and `outputs/` directories. Singularity build/cache paths are already directed there. `/home/nsassy` remains the home for SSH and small account configuration.

Both locations were writable. Home is on the system ext4 volume, about 439 GiB total / 188 GiB free; RAID is on a separate ext4 volume, about 6.93 TiB total / 2.99 TiB free in the final snapshot. These are shared filesystem capacities, not an assigned quota. IT's path guidance does not itself forbid home storage. Quota, backup and retention policy remain unknown (`quota -s` returned 1 with no output). Existing project footprint was about 2.03 GiB; no multi-gigabyte kitchen or model asset copy was made to DGX.

## Container architecture

Keep Dockerfiles as the build recipes. Export exact core/simulator images, verify archive hashes, convert to SIF, and record the new SIF hashes separately. Run explicit batch commands with read-only source/assets, separate outputs, a clean environment, hidden home and network disabled. These steps were executed using existing images; no Docker daemon, sudo, host package installation or host runtime changes were needed. The version-matched [Singularity Docker guide](https://docs.sylabs.io/guides/3.11/user-guide/singularity_and_docker.html) describes this conversion route.

The owned Python ports and artifact semantics remain the replacement boundary; Compose is a host-specific launcher, not a required research interface. This assessment adds a bounded diagnostic launcher, not a production Singularity orchestration layer. Detached timeout cleanup, resource enforcement and large-worker lifecycle remain unqualified. The missing driver dependency is explicitly bound and hashed; future driver changes require rechecking that bind.

## Rendering limit and next bounded step

The strict primitive test failed exact restored-RGB equality. Controlled stationary/restore diagnostics found exact physics state, but differences of one intensity level in at most 14 pixels of a 128×128 frame. Differences also occur without changing physics. Disabling OpenGL dithering did not fix them. No tolerance was relaxed, and this is not established to be either harmless to a scorer or a large rendering-corruption defect.

Close this initial feasibility investigation here. If simulator work is allocated next, first isolate the small stationary-render variation with at most one predeclared renderer-setting comparison and independent repeated frames, retaining the existing profile as control. Resolve the cause or document a scientifically justified observation criterion before a new qualification run; do not adjust criteria after seeing candidate outcomes. If the boundary remains unresolved, keep DGX for CPU work and qualify the simulator on the 5090 instead.

Only after that gate, stage the existing pinned kitchen assets on RAID, verify their full tree, and qualify one fixed kitchen plus fresh-process prefix reconstruction. No need to move model weights or PandaSim for that step. Use the existing task/action/camera contract; do not start candidate collection until reconstruction, rendering, model competence and meaningful candidate opportunity are qualified. The 5090's full model path still needs its separately agreed GPU window and kernel checks.

The strongest objection to using DGX is engineering diversion: eight large-memory GPUs do not compensate for an unsupported model stack or unresolved observation repeatability. Its CPU/Singularity results justify keeping it as an additional worker, not switching the foundation or promising research throughput.
