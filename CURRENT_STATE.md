# Current state

Updated 3 November 2026. **Latest instruction: file preparation only for now; wait for a free GPU window. Runtime work is deferred.** The user authorized modular Docker integration and GPU checks, then selected the RTX5090 machine. This supersedes the earlier GPU deferral for the bounded qualification stage. Policy training, large research sweeps and physical robot experiments remain outside this allocation.

## Completed source and integration step

Pinned Cosmos Policy, compatible RoboCasa and robosuite sources are fetched under ignored external/ and remain clean. The public policy/statistics/embeddings revision and content hashes are pinned. The required separate video tokenizer initially denied access; after the user granted access, the dry run passed and its content hash was resolved. Small config/statistics bytes matched their published Git blob IDs. Large model assets remain undownloaded.

The source inventory now covers the PandaOmron composite controller, arm/base/torso/gripper state, environment counters/RNG, observable sampling caches and the microwave on/off latch used by the first development task. Flat physics state is insufficient. Fresh-process episode/prefix reconstruction is the first procedure to qualify; arbitrary snapshot restoration is explicitly unsupported. The previous 32-step target/16-step execution/end-clamping findings remain in force.

Implemented a dependency-light CPU core, versioned semantic interfaces, configuration/plugin selection, integrity checks, explicit upstream patch, native RoboCasa construction/action adapter and source-integrated Cosmos joint-generation adapter. Separate core/sim/model Docker recipes isolate dependencies. The model image and inference adapter have not been executed. A complete collector/scorer transport is planned, not implemented. See [architecture](docs/ARCHITECTURE.md) and [source/asset audit](docs/RUNTIME_SOURCE_AUDIT_2026-11-03.md).

## Executed checks

The CPU and simulator images build. All 21 tests pass inside Docker: 8 new boundary tests and 13 preserved candidate-record tests. The owned arm-controller dictionary exactly matches the pinned official data-only pickle. RoboCasa/robosuite imports and source controller composition pass; no kitchen task was instantiated.

The local RTX5070 Laptop has 8151 MiB VRAM and driver 580.95.05. A small BF16 matrix multiplication passes under the existing pinned Torch2.11/CUDA13 image. MuJoCo 3.2.6 renders through NVIDIA EGL: 3 recreated contexts return identical reference images, a known geometry move changes pixels, and restoration recovers the original RGB and physics integration state exactly. This does not certify RoboCasa reset/inference coexistence, task outcomes or the model's older Torch2.7/CUDA12.8 runtime. Exact evidence, image identities, package freeze and limitations are saved in [integration results](diagnostics/integration_2026-11-03/README.md).

## Remote status and next action

The user completed SSH-key configuration. Fresh key-only connections from the agent execution environment now succeed to lab-5090 and lab-amd as nirsassy, independently of previous SSH masters. See [verification](diagnostics/ssh_2026-11-03/key_auth.json) and [access guide](docs/UNATTENDED_ACCESS.md). Key availability after reboot/logout remains untested. Runtime deferral and Docker/GPU prerequisites remain in force.

Additional resource assessed: [lab-amd](docs/AMD_WORKSTATION_ASSESSMENT.md) has a 32 GB R9700, Ryzen 9950X and about 64 GB RAM. Read-only metadata shows 100% GPU activity, about 19 GB allocated and Docker socket denial. It is a prospective simulator/ROCm evaluator worker; keep the 5090 as the first Cosmos target. No AMD project, container or compute experiment was started. The assessment records custom-kernel risks and conditional qualification steps.

The reusable SSH connection now works. Created `/home/nirsassy/SAIL/World-Model-Decisions` from committed snapshot 7db8d93, with no remote Git endpoint. Host-side 21 CPU tests and Compose config validation pass. Ignored .env sets UID/GID 1006 for container output ownership. All three source dependencies are fetched, clean and pinned; verification is recorded in [remote preparation](docs/REMOTE_RUNTIME.md).

The last 5090 checks showed 32607 MiB total, 11651 MiB free, 95–96% utilization and four compute jobs. Docker client/Compose are installed, but the account cannot access the daemon socket; the existing sudo check was denied. No permissions or running jobs were changed. The user selected file preparation only and waiting for a free GPU window; concurrent GPU checks are not authorized by that response. No remote GPU or container job has run.

Continue from [NEXT_RUNTIME_STAGE.md](docs/NEXT_RUNTIME_STAGE.md) when Docker access and a suitable GPU allocation are available: qualify the frozen model runtime, provision hash-verified inference and kitchen assets, run one native joint prediction, then qualify reconstruction/rendering. Local tokenizer access is already granted; verify the execution account or transfer verified artifact bytes without copying credentials. Research collection remains unqualified.

No Cosmos inference, kitchen rollout, policy training, physical robot experiment or PandaSim migration has occurred. Scientific prior overlap and the positive JEPA/DINO 36/36 evidence remain unchanged; no new method or paper claim follows from engineering checks. No autonomous goal is active.
