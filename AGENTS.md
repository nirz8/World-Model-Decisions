# Instructions for World Model Decisions

**Latest user instruction, 4 November 2026: active DGX-first pipeline goal.** The 5090 will be available only partially and occasionally. Implement and test DGX limits, including a bounded Cosmos compatibility/port attempt, and establish the minimum necessary 5090 stage and why. This supersedes earlier “no port allocated”, “no autonomous goal”, and “keep 5090 as the default” statements below. Follow [DGX pipeline goal](docs/DGX_PIPELINE_GOAL.md). Use idle GPUs and bounded jobs; preserve shared-machine restrictions and all failed evidence. Model execution/engineering is now in scope; policy training and physical actuation remain outside it.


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

**Latest allocation update, 4 November 2026:** the user requested DGX suitability investigation and confirmed direct use of an idle GPU for short compatibility checks. The initial bounded investigation is completed; see docs/DGX_WORKSTATION_ASSESSMENT.md and diagnostics/dgx_2026-11-04/README.md. Preserve intentional Docker restrictions; installed Singularity successfully ran core/simulator images. The user separately verified Docker access on lab-5090, but its agreed GPU window remains unresolved. AMD Docker setup remains deferred. No campaign, training, hardware actuation or autonomous goal is implied. Recheck idleness before each later authorized DGX check.

On 3 November 2026 the user explicitly authorized codebase integration, Docker architecture and GPU checks, superseding the earlier deferral for those tasks. The RTX5090 is the selected full-model target. Local host/Docker/CUDA and bounded simulator/render qualification are authorized. Read docs/ARCHITECTURE.md, docs/RUNTIME_SOURCE_AUDIT_2026-11-03.md and docs/NEXT_RUNTIME_STAGE.md before continuing. Proceed with the documented bounded engineering stage; no policy training, large experiment sweeps, hardware actuation or unrelated study revival is authorized by this request. Do not treat account-gated assets or unreachable remote hardware as available. No new autonomous research goal is implied.

Keep model, simulator, scorer and coordinator dependencies separate. All upstream edits must be explicit patches against pinned source; preserve clean external checkouts. Runtime jobs use isolated containers with versioned semantic interfaces and artifact provenance. Run appropriate CPU and runtime checks after changes. The current adapters and synthetic tests are not a qualified collector; arbitrary restoration remains unsupported until measured.

Use official Cosmos Policy plus its RoboCasa fork as the first foundation to qualify, with a thin owned harness. No PandaSim code migration now. Preserve `/home/nir-sassy/SAIL/PandaSim`, `/home/nir-sassy/SAIL/VLA-Rule-Transfer` and the discovery project's existing evidence. A future Panda backend should use versioned interfaces; consult PandaSim's then-current instructions before changing it.

Hardware is a Franka Emika Panda; physical sensors, driver/control timing and access are still unqualified. RTX5090 remains the first full Cosmos target; recheck allocation before runtime work. DGX has 8×V100-SXM2-32GB and account nsassy/1005, with the project at `/raid/users_data/nsassy/World-Model-Decisions`. Keep its images, cache, temporary builds and outputs on RAID; home-storage prohibition/quota/backup policy are unknown. Fresh research-key SSH works for all three aliases; key lifetime after reboot remains unqualified. No Docker permission or host runtime changes are needed/proposed on DGX.

DGX core tests and launch isolation pass. Actual V100 primitive rendering works with an explicit, hashed NVIDIA driver-library bind, but exact RGB repeatability remains failed: small one-level stationary differences persist even with dithering disabled. Physics state roundtrips are exact; full kitchen/replay and downstream significance remain unqualified. Do not loosen criteria to rescue outcomes. The pinned Cosmos optimized stack is outside documented V100 support; no model execution failure was measured and no port is allocated. Read the DGX assessment before using it as a simulator/scorer worker. AMD R9700 remains a prospective unqualified auxiliary worker. Local RTX5070 Laptop 8 GB is not accepted for full Cosmos inference. Do not weaken baselines to fit local memory or treat aggregate multi-GPU memory as one process's pool.

Never commit credentials, large datasets, model weights, generated runs or copied private manuscripts. Keep source provenance and small illustrative fixtures versioned. Do not push or publish this local repository without user instruction. Keep CURRENT_STATE.md, CONTINUE_HERE.md and docs/DECISIONS.md synchronized as work changes.
