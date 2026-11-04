# Current state

Updated 4 November 2026. **Current allocation: non-GPU preparation; the user has now verified Docker access on the 5090, while a GPU window remains unresolved.** The user asked what else could be prepared with 15–16 GB free. Assets, CPU checks and job tooling are in scope; container builds/runs, policy training, research sweeps and physical robot work remain deferred. No autonomous goal is active.

## Foundation and measured checks

Pinned Cosmos Policy, compatible RoboCasa and robosuite sources are fetched locally and on lab-5090; external checkouts remain clean. The owned CPU core, versioned semantic interfaces, configuration checks, explicit upstream patch, native simulator adapter and joint Cosmos adapter exist. Model and simulator dependencies remain isolated in Docker. The full collector/scorer transport is not implemented and `configs/qualification.json` remains unqualified.

Earlier core/simulator images built, with 8 boundary and 13 candidate-record tests passing. The controller dictionary matches the official data-only pickle. Package imports, small local BF16 CUDA and primitive NVIDIA EGL lifecycle checks passed. These checks did not instantiate a kitchen or run the model. See [historical measured integration](diagnostics/integration_2026-11-03/README.md).

Latest preparation adds bounded host jobs, safe archive provisioning and a read-only kitchen asset mount. All 17 core tests pass locally; all 30 core/candidate-record tests and Compose validation pass remotely after the launch SSH disconnects. The four inference files (4.88 GB) passed pinned checksums locally and after transfer to the 5090. The original kitchen archives (3.72 GB) and assembled local tree (8.46 GB, 34,675 files) are hashed. The same kitchen archives are now provisioned on the 5090, with an assembled tree matching the local tree exactly and a separate full-file verification passing. The newer HF kitchen archive set differs and was not substituted. See [operating guide](docs/PRE_GPU_PREPARATION.md) and [dated preparation evidence](diagnostics/preparation_2026-11-03/README.md) for final per-host checks.

The native source audit identifies controller state, RNG, observable caches and a task latch outside flat physics state. Fresh-process episode/prefix reconstruction is the first procedure to qualify; arbitrary snapshot restoration remains unsupported. Preserve paired full 32-action futures, distinguishing them from 16-step execution plus continuation and end-clamped targets.

## Access and next action

New resource checked on 4 November: [lab-dgx](docs/DGX_WORKSTATION_STATUS.md), account nsassy, has eight 32 GB V100s, all idle at inspection. Docker access is denied and Compose unavailable, but a subsequent read-only check found SingularityCE 3.11.4-jammy installed. Consider an administrator-supported Singularity path for Docker-derived images; actual image/GPU compatibility is untested. At the user's explicit request, the existing research public key was installed and lab-dgx added to the local identity block. Fresh key-only authentication now passes without the temporary master. No DGX installation/workload or model-compatibility test has run.

Fresh key-only SSH was reverified on 4 November for all three aliases: nsassy on lab-dgx, nirsassy on lab-5090 and lab-amd. The two original hosts had also passed after the user's earlier reported inactivity logout. No old master socket is needed in this local session. Access after reboot/key-agent destruction remains unqualified; authentication does not allocate compute. See [access guide](docs/UNATTENDED_ACCESS.md).

The 5090 checkout is `/home/nirsassy/SAIL/World-Model-Decisions`, with local Git and UID/GID 1006 configured. A fresh read-only snapshot showed 16,743 MiB free / 32,607 MiB total and 92% GPU utilization. On 4 November the user supplied successful output from fresh-SSH `docker ps` without sudo; Docker access is now verified by the user. The agent did not change permissions or jobs, and no remote GPU or container workload has run. Recheck current allocation rather than relying on this snapshot.

The AMD R9700 remains a prospective simulator/scorer worker, not a qualified Cosmos replacement; its previous inspection found a busy GPU and Docker denial, and the user deferred its Docker setup on 4 November. No AMD project or runtime was installed. See [assessment](docs/AMD_WORKSTATION_ASSESSMENT.md).

After the prerequisites are satisfied, follow [NEXT_RUNTIME_STAGE.md](docs/NEXT_RUNTIME_STAGE.md): build and qualify the frozen model runtime, verify the actual kernel path, run one joint prediction with peak memory recorded, then qualify kitchen construction/reconstruction/rendering. Container timeout cleanup needs a separate implementation and check; the new host runner only owns foreground process groups.

No Cosmos inference, kitchen rollout, policy training, physical robot experiment or PandaSim migration has occurred. Scientific prior overlap and positive JEPA/DINO 36/36 evidence remain unchanged. Preparation is not a new method or a research result.
