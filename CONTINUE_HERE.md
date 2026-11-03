# Continue this investigation

Read AGENTS.md, README.md and CURRENT_STATE.md, then [architecture](docs/ARCHITECTURE.md), [new source/asset audit](docs/RUNTIME_SOURCE_AUDIT_2026-11-03.md), [next runtime stage](docs/NEXT_RUNTIME_STAGE.md) and the [experiment program](literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md).

## Do not redo completed work

The target/timestamp audit, 13-test record diagnostic, immutable inference metadata and selected task/controller state inventory are saved. Sources are fetched and pinned. Separate CPU/simulator images build; 8 core tests, 13 record tests, source-controller parity, package/config imports, local BF16 CUDA and primitive NVIDIA EGL lifecycle checks pass. Model image, large assets, kitchen construction, actual Cosmos inference and full replay remain unqualified. See [measured results](diagnostics/integration_2026-11-03/README.md).

The user granted tokenizer access. Local `hf download --dry-run` now succeeds; exact content hash is saved. Do not ask them to accept the same terms again. Verify target-machine access when necessary and keep credentials outside this repository.

## Immediate continuation

The user completed SSH-key setup. Fresh key-only connections from the agent execution environment now succeed on both lab-5090 and lab-amd as nirsassy, with connection sharing and password prompting disabled. Read [UNATTENDED_ACCESS.md](docs/UNATTENDED_ACCESS.md) and its verification record. Prefer fresh batch-mode SSH; no manual master is needed while the local key remains available. Reboot/logout availability is untested. Keep authentication, persistent jobs and agent availability separate; no scheduling or runtime resumption is implied.

The user also provided lab-amd; its [read-only assessment](docs/AMD_WORKSTATION_ASSESSMENT.md) is saved. It is a prospective simulator/scorer worker, not a qualified Cosmos replacement. The AMD GPU was busy and Docker denied at inspection. No runtime work or AMD migration is authorized by that suitability question. Preserve the file-only restriction; recheck access/allocation before any later qualification. The user-opened AMD socket is `/tmp/wmd-lab-amd-%C` and may expire; passwords remain in the user's terminal only.

The SSH master is verified and a dedicated remote checkout exists at `/home/nirsassy/SAIL/World-Model-Decisions`. Read [REMOTE_RUNTIME.md](docs/REMOTE_RUNTIME.md) and its exact preflight evidence. The remote 21 CPU tests and Compose config check pass. The source-only setup is independent of Docker permissions.

Current blockers: Docker socket access is denied for nirsassy, and `sudo -n docker` is denied; the 5090 is 95–96% busy with four compute jobs. The user answered: prepare files only for now, and wait for a free GPU window. These questions are resolved; do not re-ask them or start concurrent checks. Do not silently start a heavy shared-GPU run, change permissions or stop existing jobs. No remote container/model inference has executed. Do not repeat the password question: the user enters it only in their own terminal, using the documented master command if the connection expires.

Use `ssh -o BatchMode=yes lab-5090 ...` for future connections. Fresh key-only authentication is verified; the old /tmp master socket is no longer required. Current work is file preparation only. When Docker access and a free GPU window become available, recheck current state before resuming NEXT_RUNTIME_STAGE.md: build the frozen model profile, qualify kernels, provision verified assets, run one native joint sample and qualify reconstruction/render lifecycle. Remote .env already sets UID/GID 1006. Keep local and remote project commits synchronized without overwriting remote edits. Preserve VLA-Rule-Transfer-screen and other jobs/workspaces.

Keep full 32-action samples before truncation; distinguish full-chunk forecasts from 16-step+continuation utility; retain early terminations and invalid attempts. No research collection before qualification, no policy training, hardware actuation or autonomous goal is allocated.
