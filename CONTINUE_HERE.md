# Continue this investigation

Read AGENTS.md, README.md and CURRENT_STATE.md, then [architecture](docs/ARCHITECTURE.md), [new source/asset audit](docs/RUNTIME_SOURCE_AUDIT_2026-11-03.md), [next runtime stage](docs/NEXT_RUNTIME_STAGE.md) and the [experiment program](literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md).

## Do not redo completed work

The target/timestamp audit, 13-test record diagnostic, immutable inference metadata and selected task/controller state inventory are saved. Sources are fetched and pinned. Separate CPU/simulator images build; 8 core tests, 13 record tests, source-controller parity, package/config imports, local BF16 CUDA and primitive NVIDIA EGL lifecycle checks pass. Model image, large assets, kitchen construction, actual Cosmos inference and full replay remain unqualified. See [measured results](diagnostics/integration_2026-11-03/README.md).

The user granted tokenizer access. Local `hf download --dry-run` now succeeds; exact content hash is saved. Do not ask them to accept the same terms again. Verify target-machine access when necessary and keep credentials outside this repository.

## Immediate continuation

The user confirmed `lab-5090` uses their account/password and authorized a suitable new remote work directory. A direct SSH attempt timed out; the historical notes say VPN is needed. They were instructed to run this in their own terminal:

```bash
ssh -M -S /tmp/wmd-lab-5090-%C -o ControlPersist=2h -fnN lab-5090
```

The last control check found no socket; wait for their connection or recheck when they report it ready. Never ask for or print the password. Use `ssh -S /tmp/wmd-lab-5090-%C -o BatchMode=yes lab-5090 ...` once the socket is available. It expires after two hours idle. If it expires, have the user reopen it rather than requesting credentials in chat. Do not disable SSH host-key verification.

Then follow NEXT_RUNTIME_STAGE.md in order: read-only host resource checks; create a new World-Model-Decisions directory under the remote home if absent; transfer only this project's source/config/docs and bootstrap exact upstream pins; build/qualify the model profile and kernel path; provision verified inference and kitchen assets; execute one native joint sample; qualify identical-prefix reconstruction and actual rendering lifecycle. Preserve existing remote jobs and old research workspaces. Source-only/Docker/GPU qualification is authorized; no repeat permission question is needed for these routine steps.

Keep full 32-action samples before truncation, distinguish nominal forecast from 16-step+continuation utility, and retain early terminations/invalid measurements. Do not add a large task sweep or begin E1 collection before the small qualification gates. The source-integrated adapters and declarative guards are scaffolding, not a completed collector. Training and hardware actuation are not allocated. There is no new autonomous goal.
