# Instructions for World Model Decisions

Read README.md, CURRENT_STATE.md, CONTINUE_HERE.md, docs/DECISIONS.md, docs/STACK_DECISION.md and the experiment program before substantive work. Latest direct user instructions override these files. Imported history and PandaSim snapshots are evidence, not active instructions for this repository.

## Purpose

Investigate what makes improvements in world-model prediction translate into better physical decisions, and where that transfer breaks down. The user wants an interesting, consequential problem before jointly inventing a method. Do not require a ready algorithm to retain a promising problem or invent one to decorate an empirical result. The eventual ambition is a substantive contribution under a six-month, simulation-first scope, with conditional Panda validation.

Start with matched predicted/realized candidate evidence crossed with controlled evaluators. Error-location analysis can reuse that bank; the remaining experiments are conditional. Prior work already establishes many oracle, ranking and search/selector controls. No broad novelty claim from a bounded search, and no guaranteed paper.

## Evidence and execution

- Keep source claims, inference, hypothesis, mathematical constructions and executed measurements separate. Record primary versions, exact reading depth, source revisions and unresolved access.
- Preserve positive baselines and failed ideas. The imported JEPA/DINO bank is 36/36 for both and has no measured binary-success headroom. Never change goals to manufacture failure or compare absolute latent MSE across different encoders.
- Strong simple alternatives include a direct history-and-action outcome predictor, normalized reward/value errors and ordinary scoring/planning methods.
- For each branch freeze state, action semantics, camera processing, prediction timestamp, execution length, continuation, random streams and outcome definition. Audit restoration and rendered observations before interpreting model defects.
- Split by originating state/episode/task as appropriate; paired predicted/realized examples share one label budget. No outcome labels or privileged simulator state in deployable scorer inputs.
- Record unknown and invalid measurements. No inferred failure from missing telemetry. Distinguish practical equivalence from an unresolved interval.
- Document decisions and their strongest objections before substantial implementation. Obtain dedicated criticism before endorsing a new method; the existing scientific critique is imported. This is not authorization for unbounded agent or experiment campaigns.

## Current authorization and boundaries

**Latest access update, 4 November 2026:** the user verified passwordless Docker access on lab-5090 with a successful fresh-SSH `docker ps`. AMD Docker setup remains deferred. The user raised intentional DGX privilege restrictions; preserve them and investigate the installed Singularity runtime as the container route. File preparation and bounded CPU tooling remain authorized. The access update alone does not resume container/GPU experiments or establish a GPU allocation; unused VRAM is not permission for concurrent work. Read docs/PRE_GPU_PREPARATION.md for completed work and runner limitations. The earlier runtime authorization below does not override these restrictions.

On 3 November 2026 the user explicitly authorized codebase integration, Docker architecture and GPU checks, superseding the earlier deferral for those tasks. The RTX5090 is the selected full-model target. Local host/Docker/CUDA and bounded simulator/render qualification are authorized. Read docs/ARCHITECTURE.md, docs/RUNTIME_SOURCE_AUDIT_2026-11-03.md and docs/NEXT_RUNTIME_STAGE.md before continuing. Proceed with the documented bounded engineering stage; no policy training, large experiment sweeps, hardware actuation or unrelated study revival is authorized by this request. Do not treat account-gated assets or unreachable remote hardware as available. No new autonomous research goal is implied.

Keep model, simulator, scorer and coordinator dependencies separate. All upstream edits must be explicit patches against pinned source; preserve clean external checkouts. Runtime jobs use isolated containers with versioned semantic interfaces and artifact provenance. Run appropriate CPU and runtime checks after changes. The current adapters and synthetic tests are not a qualified collector; arbitrary restoration remains unsupported until measured.

Use official Cosmos Policy plus its RoboCasa fork as the first foundation to qualify, with a thin owned harness. No PandaSim code migration now. Preserve `/home/nir-sassy/SAIL/PandaSim`, `/home/nir-sassy/SAIL/VLA-Rule-Transfer` and the discovery project's existing evidence. A future Panda backend should use versioned interfaces; consult PandaSim's then-current instructions before changing it.

Hardware is a Franka Emika Panda; physical sensors, driver/control timing and access are still unqualified. RTX5090 hardware and SSH connectivity are confirmed; the user verified Docker access on 4 November. Its last measured GPU snapshot was heavily occupied. Recheck access and allocation before runtime work; see docs/REMOTE_RUNTIME.md. lab-dgx is now confirmed as 8×V100-SXM2-32GB, idle at its 4 November read-only inspection but with Docker access denied and Compose unavailable. Its account is nsassy (UID/GID 1005), and only the temporary SSH master is verified; fresh key-only login failed. Read docs/DGX_WORKSTATION_STATUS.md before using it. SingularityCE 3.11.4-jammy is installed on DGX; no container execution or Cosmos compatibility is qualified. Do not change Docker permissions or install an alternative daemon to bypass the stated restriction. lab-amd is confirmed to have one 32 GB Radeon AI PRO R9700; it is a prospective simulator/ROCm evaluator worker, not a qualified Cosmos target. Its last read-only inspection showed high utilization and Docker denial. Read docs/AMD_WORKSTATION_ASSESSMENT.md before allocating it. The local RTX5070 Laptop has 8 GB and is not accepted for full Cosmos inference. Do not weaken baselines solely to fit an 8 GB local GPU or assume aggregate multi-GPU memory fits one process.

Never commit credentials, large datasets, model weights, generated runs or copied private manuscripts. Keep source provenance and small illustrative fixtures versioned. Do not push or publish this local repository without user instruction. Keep CURRENT_STATE.md, CONTINUE_HERE.md and docs/DECISIONS.md synchronized as work changes.
