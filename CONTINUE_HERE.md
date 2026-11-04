# Continue this investigation

Read AGENTS.md, README.md and CURRENT_STATE.md, then [pre-GPU preparation](docs/PRE_GPU_PREPARATION.md), [architecture](docs/ARCHITECTURE.md), [source audit](docs/RUNTIME_SOURCE_AUDIT_2026-11-03.md), [next runtime stage](docs/NEXT_RUNTIME_STAGE.md) and the [experiment program](literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md).

## Current authorization

Continue file/asset preparation and bounded CPU tooling. On 4 November the user verified Docker access on lab-5090; AMD setup is deferred. This access confirmation alone does not resume container/GPU experiments; the agreed GPU window remains unresolved. The latest 5090 snapshot has about 16.4 GiB free but 92% utilization; do not start concurrent inference based on free VRAM alone. Do not change permissions or other users' jobs, restart password questions, or create a monitoring daemon.

## Do not redo completed work

Sources, metadata, target/timestamp audit and controller inventory are saved. The earlier core/sim images, 21 CPU tests, source-controller parity, imports, local BF16 arithmetic and primitive EGL lifecycle checks passed. The four inference files are now locally downloaded and checksum-verified on both machines; no HF credential transfer or repeat license acceptance is needed. The original kitchen assets are pinned, assembled and separately verified on both machines with matching tree identities. All 30 remote CPU tests and Compose validation passed in a detached job. Consult the [new diagnostic](diagnostics/preparation_2026-11-03/README.md) for those checks; do not substitute the newer archive set.

`scripts/run_job.py` provides bounded foreground CPU jobs and optional tmux persistence with logs/status. It does not yet provide Docker-container cleanup, reboot persistence or a scheduler. Missing results mean unknown/incomplete. Use a unique job ID for every run.

## Next bounded steps

The newly inspected [lab-dgx](docs/DGX_WORKSTATION_STATUS.md) has eight idle 32 GB V100s at the 4 November snapshot, with system Docker access denied and Compose unavailable. Fresh key-only authentication is now configured and verified. SingularityCE 3.11.4-jammy is installed and is the candidate container route, subject to lab policy and qualification. Preserve the user-noted Docker restriction. Use fresh `ssh -o BatchMode=yes lab-dgx ...`; the old shared socket is optional and no manual reconnection is required while the local key remains available. No DGX project exists or runtime allocation is implied; compatibility needs assessment before choosing it over the 5090.

1. Asset staging is complete on both machines. Keep ignored assets outside clean upstream checkouts and mount them through `compose.assets.yaml`; verify again before later environment qualification if the assets may have changed.
2. Once Docker access and GPU allocation are confirmed, follow NEXT_RUNTIME_STAGE.md. Build the frozen model profile, qualify kernels, then run one serial native joint sample and measure peak VRAM. The model image is unbuilt and actual model/kitchen/replay behavior remains unqualified.
3. Qualify named-container timeout cleanup before unattended Docker jobs. Qualify prefix reconstruction, camera processing and teardown/recreation before research collection.

Use fresh `ssh -o BatchMode=yes lab-5090 ...`; the remote project is `/home/nirsassy/SAIL/World-Model-Decisions`. Fresh authentication also passed after the reported inactivity logout, but reboot/key-agent lifetime is untested. Keep local and remote commits synchronized without overwriting edits. Preserve other projects/jobs. AMD stays an optional future worker; no migration is allocated.

Keep full 32-action samples before truncation; distinguish full-chunk forecasts from 16-step+continuation utility, and retain invalid/early-ended attempts. No training, hardware actuation, research collection or autonomous goal is allocated by the current preparation request.
