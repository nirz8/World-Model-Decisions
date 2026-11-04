# Continue this investigation

**Latest user instruction, 4 November 2026: active DGX-first pipeline goal.** The 5090 will be available only partially and occasionally. Implement and test DGX limits, including a bounded Cosmos compatibility/port attempt, and establish the minimum necessary 5090 stage and why. This supersedes earlier “no port allocated”, “no autonomous goal”, and “keep 5090 as the default” statements below. Follow [DGX pipeline goal](docs/DGX_PIPELINE_GOAL.md). Use idle GPUs and bounded jobs; preserve shared-machine restrictions and all failed evidence. Model execution/engineering is now in scope; policy training and physical actuation remain outside it.


Read AGENTS.md, README.md, CURRENT_STATE.md, [DGX assessment](docs/DGX_WORKSTATION_ASSESSMENT.md), [measured DGX evidence](diagnostics/dgx_2026-11-04/README.md), [architecture](docs/ARCHITECTURE.md), [next runtime stage](docs/NEXT_RUNTIME_STAGE.md) and the [experiment program](literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md).

## Current authorization and completed assessment

On 4 November the user requested DGX suitability work and confirmed direct use of an idle GPU for short checks. That initial assessment is now complete. Preserve intentional Docker restrictions and use the installed Singularity route. Recheck a selected GPU immediately before any later short check; no reservation, multi-GPU allocation or autonomous campaign is implied. The 5090 still needs its separately agreed GPU window despite user-verified Docker access. AMD setup remains deferred.

DGX project: `/raid/users_data/nsassy/World-Model-Decisions`, account nsassy/1005. Images/cache/temp/outputs are on RAID; `/home/nsassy` remains for account configuration. Existing core/simulator Docker images are converted and hashed as SIFs. All 30 CPU tests and launch-isolation checks passed, as did simulator imports/controller composition. Do not rebuild or recopy these merely to resume.

The GPU renderer runs after explicitly binding the missing NVIDIA gpucomp library. **Exact image repeatability is still failed:** physics roundtrips are exact; stationary/restored frames differ by at most one intensity level in 14 pixels of 128×128. The controlled dither test did not fix it. Keep failed probes and both diagnostic outcomes; no acceptance tolerance was changed. A diagnostic exit code 0 is not qualification success.

Keep the 5090 as the Cosmos target. The DGX's V100 architecture is outside the pinned optimized libraries' documented support; no actual Cosmos load was attempted. A dtype/kernel port is a separate task, not the next default action.

## Next bounded work

1. If continuing DGX simulator qualification, predeclare one renderer-setting comparison to diagnose the stationary variation, with independent repeated frames and the existing profile as control. Resolve the cause or justify a criterion before a fresh qualification run. If still unresolved, retain DGX for CPU work and qualify the simulator on 5090. Do not launch a broad rendering search.
2. After that gate, copy the existing pinned kitchen assets to RAID and verify their tree. Qualify one fixed kitchen and fresh-process prefix reconstruction using the documented camera/action contract. No model weights or PandaSim migration are needed for this DGX step.
3. Once the 5090 GPU window is available, follow NEXT_RUNTIME_STAGE.md: build the frozen model profile, qualify actual kernels, then one serial native joint sample with peak memory recorded. Blackwell support of that older profile still needs measurement.
4. Qualify named-container timeout cleanup before unattended container runs. Research collection requires model competence, rendering/reconstruction integrity and repeatable candidate opportunity; these are not yet established.

## Preserve completed preparation

Four inference files and the original kitchen assets are checksum-verified locally and on 5090. Sources, forecast timestamps, controller audit and 30 CPU checks are documented in [preparation](docs/PRE_GPU_PREPARATION.md). No repeat credential/license procedure is needed. Keep external checkouts clean; do not substitute the newer kitchen archives.

Use fresh `ssh -o BatchMode=yes lab-dgx` or `lab-5090`; no manual master connection is required while the local identity remains available. The 5090 checkout is `/home/nirsassy/SAIL/World-Model-Decisions`. Keep all three project checkouts synchronized by guarded fast-forward without overwriting edits. Raw jobs/images remain ignored; version small evidence summaries and source provenance.

Keep all 32 paired actions before truncation. Distinguish full-chunk forecasts from 16-step-plus-continuation utility and retain invalid/early-ended attempts. No policy training, hardware actuation or research campaign has run. Do not modify the discovery workspace or PandaSim as part of this stack work.
