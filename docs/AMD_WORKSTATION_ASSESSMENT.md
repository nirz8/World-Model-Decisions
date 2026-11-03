# AMD workstation suitability

Assessed 3 November 2026. **Use lab-amd as a prospective simulator and evaluator worker; retain lab-5090 for the initial Cosmos qualification.** The additional 32 GB GPU is useful, but the pinned CUDA model image is not an AMD image. A Cosmos port is a separate compatibility effort, not a prerequisite for answering the research question.

The user supplied the host alias and opened an SSH master. Only read-only host metadata and source review were performed. File-preparation-only and waiting-for-a-free-GPU-window instructions remain in force. No AMD workspace, environment, container, model download, GPU arithmetic, rendering or inference was started. No permissions, jobs, clocks or drivers were changed.

## Measured host facts

[Preflight JSON](../diagnostics/amd_2026-11-03/preflight.json), sampled at 12:41 UTC:

| Item | Observation |
|---|---|
| Host/account | lab-amd / amd-workstation, nirsassy UID/GID 1008 |
| GPU | One Radeon AI PRO R9700, gfx1201, 64 compute units, nominal 32 GB GDDR6; AMD SMI reports 32624 MB |
| Occupancy | 100% graphics activity, 19301 MB used, 13323 MB free at inspection |
| CPU/RAM | Ryzen 9 9950X, 16 cores / 32 threads; about 62.3 GiB OS-visible RAM, 52.3 GiB available |
| Storage | About 3.2 TiB free on the home filesystem |
| OS/software | Ubuntu 24.04.4, kernel 7.0.0-38; AMD SMI 26.5.0 reports ROCm 7.14.0 |
| Device access | Account belongs to video/render; /dev/kfd and renderD128 are readable/writable |
| Containers | Docker client 29.7.1 and Compose 5.3.1; daemon socket denied to this account |
| Python | System Python 3.12.3 has no torch distribution metadata; other environments were not inspected |

AMD SMI's process query reported no running processes despite high device activity and substantial allocated memory. Process visibility is therefore unresolved; it does **not** establish an idle GPU or identify an owner. No attempt was made to escalate process access. These observations are a point-in-time snapshot, not a reservation or benchmark. The SMI version string does not establish a complete, usable development SDK or PyTorch installation.

Follow-up at 12:55 UTC on 3 November: `rocm-smi --showpids` successfully exposed two KFD compute processes, and `ps` identified both as owned by **amintz**: PID 2495604 (10057134080 bytes VRAM) and PID 2496905 (10017357824 bytes). `amd-smi process` still reported none, so use the successful ROCm SMI query for this snapshot. See [ownership evidence](../diagnostics/amd_2026-11-03/process_owners.json). No process was changed.

## Workload fit and recommendation

| Workload | Fit | Required qualification |
|---|---|---|
| CPU coordinator, artifact preparation, statistical analysis | Strong prospective use of the CPU/RAM | Reproduce the CPU environment when runtime work resumes |
| Pinned RoboCasa/MuJoCo replay and RGB collection | Promising; CPU physics plus AMD OpenGL rendering could offload the 5090 | AMD container device/graphics configuration, real hardware rendering, kitchen integrity and reconstruction checks |
| Vision feature extraction, learned evaluators, direct history/action outcome baseline | Promising for implementations using supported PyTorch operations | Pinned ROCm image and exact encoder/scorer forward and numerical checks; fitting remains a later separately specified experiment |
| Frozen Cosmos joint action/future/value inference | Memory capacity is plausible, but not a drop-in runtime | Port custom dependencies and dispatch, then establish output/behavior parity and actual memory/throughput |
| Policy training / Panda runtime migration | Not allocated by this assessment | No reason to expand scope merely because hardware exists |

My recommended eventual division is **5090 → frozen candidate/future generation; AMD → simulator replay and offline evidence evaluation**. Start with the already-selected single-host reference. Move one worker at a time after qualification. The architecture permits this boundary, but cross-host artifact transport and the complete collector are still unimplemented. There is no validated throughput comparison between these GPUs, and no claim that 32 GB guarantees every model or training job fits.

## Why Cosmos needs extra work

Source review uses Cosmos commit `18a2accadf4e7a3531e56754102af5a24d2316da`:

1. The frozen profile selects CUDA-specific Torch, flash-attn, NATTEN and Transformer Engine packages. Our model image starts from NVIDIA CUDA 12.8, and Compose reserves NVIDIA devices. These files cannot be reused unchanged for AMD.
2. `minimal_v4_dit.py` imports Transformer Engine and its rotary-position helper, and constructs TE RMSNorm layers even when a different attention backend is selected. Merely choosing the existing `torch` attention option does not remove this dependency.
3. A ROCm Transformer Engine collaborator stated on 1 July 2026 that R9700 support was not planned ([primary comment](https://github.com/ROCm/TransformerEngine/issues/520#issuecomment-4859809581)). The issue concerns FP8; its reporter's wider claims are not our measurements. Our BF16 inference has not been tested, so this is support/porting risk, not proof that every TE operation fails or that an AMD port is impossible.
4. NATTEN 0.21.0's released kernels target NVIDIA. Current 0.21.7 documentation offers non-NVIDIA use through PyTorch Flex Attention, conditional on device support. That is a different version/backend, not validation of our frozen profile. The inspected Cosmos neighborhood module has an optional import; we have not established that this RoboCasa inference configuration executes sparse NATTEN kernels. Do not treat every installed package as a demonstrated active blocker.
5. The inspected generic attention dispatcher uses NVIDIA compute-capability branches and a restricted SDPA backend list. This requires audit on ROCm, not a blind package substitution. PyTorch itself deliberately preserves `torch.cuda` on HIP: `.cuda()` calls alone are not a porting defect.

A PyTorch replacement for normalization/rotary/attention operations may be feasible, but checkpoint parameter semantics, precision and numerical behavior must be checked. We have not implemented or endorsed such a port. It should not consume the project's first experimental allocation while a native NVIDIA target exists.

## Modular preparation and bounded next check

No code was changed during this assessment. Proposed changes, conditional on resuming runtime work:

- Keep the semantic ports and model/simulator/scorer artifacts unchanged. Add separate AMD simulator and ROCm scorer profiles/images; keep the existing CUDA profile independently reproducible. Expose only the selected render device and, for compute, /dev/kfd, with the account's render/video groups. Do not transplant NVIDIA runtime reservations or mount the host Docker socket.
- Generalize the render probe to accept an explicitly expected hardware vendor/device while still rejecting software rendering. It currently requires NVIDIA and would reject a healthy AMD renderer. Preserve known-geometry motion, restoration and context-lifecycle checks.
- First obtain ordinary Docker access and an allocated free window; recheck occupancy. The observed Ubuntu 24.04.4 + kernel 7.0 combination differs from the 24.04.4/HWE 6.17 combination listed in the inspected ROCm 7.14.0 matrix. Record this qualification question; do not change the host kernel or assume a container fixes it.
- Time-box the initial AMD qualification to roughly half a working day after prerequisites: CPU checks, ROCm BF16 arithmetic and SDPA, one intended encoder forward, then primitive MuJoCo EGL integrity. These are proposed checks, not executed results or a guaranteed duration. Stop on a diagnosed compatibility blocker before building a new robotics stack.
- If those pass, qualify the actual kitchen/replay on AMD. Keep matched predicted/realized experimental arms on one declared rendering/runtime configuration; cross-vendor image differences must not masquerade as model errors. Cross-vendor images need not be byte-identical. Keep stronger within-host repeatability checks and separately assess cross-host differences.
- Only revisit a full Cosmos port if NVIDIA availability becomes the dominant bottleneck. Require a bounded component/parity check before moving the model; do not start policy training to compensate for an unqualified port.

## Primary evidence and reading depth

All checked 3 November 2026. Source facts above are separate from the recommended allocation and unexecuted feasibility hypotheses.

- [ROCm 7.14.0 compatibility matrix](https://rocm.docs.amd.com/en/docs-7.14.0/compatibility/compatibility-matrix.html): Radeon architecture/OS/kernel entries inspected; not a certification of the installed workstation. The older Radeon-specific latest page covers only through 7.2.1, so it was not treated as the current release matrix.
- [PyTorch 2.9 HIP semantics](https://docs.pytorch.org/docs/2.9/notes/hip.html): CUDA-interface reuse and HIP detection sections read. No workload-specific performance claim derived.
- [ROCm Transformer Engine issue 520](https://github.com/ROCm/TransformerEngine/issues/520): issue body and all three returned comments read, including the collaborator's July statement. No reproduction of the FP8 report.
- [NATTEN v0.21.0 README](https://github.com/SHI-Labs/NATTEN/blob/v0.21.0/README.md): full README read; blob `f50117787c8ffb99ef007b833eccd6885e6b0468`. [Current install instructions](https://natten.org/install/): opening backend/wheel/PyPI sections read; 0.21.7 flex fallback is distinct from pinned 0.21.0.
- [MuJoCo 3.2.6 Python rendering](https://mujoco.readthedocs.io/en/3.2.6/python.html#rendering): OpenGL/context lifecycle section read; supports the rendering-interface argument, not an AMD RoboCasa reproduction.
- Local pinned-source excerpts and whole-file hashes are listed in [source review](../diagnostics/amd_2026-11-03/source_review.json). No dependency imports or composed model configuration were executed on AMD.
