# DGX engineering qualification — 4 November 2026

The user authorized investigating this host and confirmed direct use of an idle GPU for short checks. This record separates container feasibility from model compatibility and scientific readiness. See the [decision and next step](../../docs/DGX_WORKSTATION_ASSESSMENT.md).

## Executed

All jobs used account nsassy and the isolated RAID checkout. Conversion/import CPU affinity was restricted to two cores. Each GPU launch selected device 0 after an immediate idleness check; no other device was selected. Every job had an exclusive ID and a timeout.

| Job | Result | Elapsed |
|---|---|---:|
| dgx-build-core-01 | Existing Docker archive converted to SIF | 16.7 s |
| dgx-build-sim-01 | Existing Docker archive converted to SIF | 168.9 s |
| dgx-cpu-01 | 17 core + 13 candidate tests; isolation checks passed | 4.7 s |
| dgx-imports-01 | RoboCasa/robosuite imports and controller composition passed | 3.1 s |
| dgx-render-01 | Failed: EGL initialization | 1.4 s |
| dgx-render-02 | Failed: exact restored-image equality | 1.3 s |
| dgx-render-stability-01 | Diagnostic completed; stationary and restored pixels differ slightly | 1.4 s |
| dgx-render-dither-01 | Diagnostic completed; disabling dithering did not remove differences | 1.4 s |

Successful diagnostic execution does not mean the strict render qualification passed. That qualification remains failed. The 11:06 UTC final snapshot had all eight GPUs idle and no compute jobs reported; availability is a snapshot, not a reservation.

CPU checks established read-only source mounts, hidden host home/project paths, a clean environment, no GPU device exposure and a distinct loopback-only network namespace. This is qualification of the tested launch, not a security certification or a general-purpose scheduler.

## Rendering interpretation

The initial EGL failure was traced to a missing driver dependency: host `libnvidia-eglcore.so.580.178.04` needed `libnvidia-gpucomp.so.580.178.04`, which the installed Singularity NVIDIA list did not bind. A project-local, read-only bind of the actual host library plus an explicit NVIDIA vendor manifest allowed rendering. No driver or system runtime configuration was changed.

Both three-context diagnostics identified the renderer as NVIDIA Tesla V100. Physics integration-state roundtrips were exact. Stationary/restored comparisons nevertheless differed by at most one intensity level in at most 14 of 16,384 pixels. Known object motion changed approximately 1,660 pixels with mean absolute difference about 5.02 and maximum 229. Differences also occurred between stationary frames, so they are not evidence of a restoration-specific physics defect. Their precise rendering cause and downstream effect remain unknown; do not equate them with a reported broad OpenGL corruption bug.

Disabling `GL_DITHER` was predeclared after the first diagnostic and confirmed false in all three new contexts. The same class of differences remained. This rejects disabling dithering as a sufficient repair in this probe. No production rendering setting or acceptance tolerance changed. Full kitchen rendering, reconstruction, image orientation and cross-host parity remain unqualified.

## Reproduction and evidence

- [Qualification record](qualification-record.json): exact job commands, commits, timeouts, statuses, image/SIF identities, artifact summaries, final storage/GPU snapshot and SHA256 inventory of raw records.
- [Source audit](source-audit.json): pinned Cosmos files, reading depth, primary support statements and unexecuted compatibility questions.
- [Qualification launcher](qualify_runtime.py) and [stationary/restore diagnostic](render_stability.py): host-specific, bounded tools. Use a new ID for any later execution; the recorded commands are historical and their output directories must not be reused.
- Original logs and images remain under the DGX checkout's ignored `outputs/jobs/` and `outputs/dgx_qualification_2026-11-04/`. The collected small raw records also remain locally under ignored `outputs/dgx_qualification_2026-11-04/collected-runtime/`; `egl-diagnostic.json` there records the host/container dependency comparison. Raw run directories, image archives and SIFs are not committed.

No Cosmos import/inference, standalone Torch2.7 CUDA check, learned scorer, kitchen environment, candidate rollout, training or physical robot experiment ran. No kitchen/model assets were transferred to DGX. The checkout and runtime artifacts occupied about 2.03 GiB at the final snapshot, including archives, SIFs and caches.
