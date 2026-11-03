# Current state

Updated 3 November 2026. The user authorized modular Docker integration and GPU checks, then selected the RTX5090 machine. This supersedes the earlier GPU deferral for the bounded qualification stage. Policy training, large research sweeps and physical robot experiments remain outside this allocation.

## Completed source and integration step

Pinned Cosmos Policy, compatible RoboCasa and robosuite sources are fetched under ignored external/ and remain clean. The public policy/statistics/embeddings revision and content hashes are pinned. The required separate video tokenizer initially denied access; after the user granted access, the dry run passed and its content hash was resolved. Small config/statistics bytes matched their published Git blob IDs. Large model assets remain undownloaded.

The source inventory now covers the PandaOmron composite controller, arm/base/torso/gripper state, environment counters/RNG, observable sampling caches and the microwave on/off latch used by the first development task. Flat physics state is insufficient. Fresh-process episode/prefix reconstruction is the first procedure to qualify; arbitrary snapshot restoration is explicitly unsupported. The previous 32-step target/16-step execution/end-clamping findings remain in force.

Implemented a dependency-light CPU core, versioned semantic interfaces, configuration/plugin selection, integrity checks, explicit upstream patch, native RoboCasa construction/action adapter and source-integrated Cosmos joint-generation adapter. Separate core/sim/model Docker recipes isolate dependencies. The model image and inference adapter have not been executed. A complete collector/scorer transport is planned, not implemented. See [architecture](docs/ARCHITECTURE.md) and [source/asset audit](docs/RUNTIME_SOURCE_AUDIT_2026-11-03.md).

## Executed checks

The CPU and simulator images build. All 21 tests pass inside Docker: 8 new boundary tests and 13 preserved candidate-record tests. The owned arm-controller dictionary exactly matches the pinned official data-only pickle. RoboCasa/robosuite imports and source controller composition pass; no kitchen task was instantiated.

The local RTX5070 Laptop has 8151 MiB VRAM and driver 580.95.05. A small BF16 matrix multiplication passes under the existing pinned Torch2.11/CUDA13 image. MuJoCo 3.2.6 renders through NVIDIA EGL: 3 recreated contexts return identical reference images, a known geometry move changes pixels, and restoration recovers the original RGB and physics integration state exactly. This does not certify RoboCasa reset/inference coexistence, task outcomes or the model's older Torch2.7/CUDA12.8 runtime. Exact evidence, image identities, package freeze and limitations are saved in [integration results](diagnostics/integration_2026-11-03/README.md).

## Remote status and next action

The user confirmed `ssh lab-5090` and password authentication; a new working directory may be created there. The first read-only batch SSH attempt timed out. The user was given a reusable SSH control-socket command to enter their password privately; the latest socket check found no connection yet. No remote jobs or files were changed. Once reachable, inspect current resources and create an isolated project directory under the remote home; do not reuse or alter VLA-Rule-Transfer-screen.

Continue from [NEXT_RUNTIME_STAGE.md](docs/NEXT_RUNTIME_STAGE.md): qualify the frozen model runtime on 5090, provision hash-verified inference and kitchen assets, run one native joint prediction, then qualify reconstruction/rendering before a small candidate bank. Tokenizer access works locally; verify the account used on the execution machine without copying credentials into project files. The plan remains unqualified and research collection is blocked until evidence references are complete.

No Cosmos inference, kitchen rollout, policy training, physical robot experiment or PandaSim migration has occurred. Scientific prior overlap and the positive JEPA/DINO 36/36 evidence remain unchanged; no new method or paper claim follows from engineering checks. No autonomous goal is active.
