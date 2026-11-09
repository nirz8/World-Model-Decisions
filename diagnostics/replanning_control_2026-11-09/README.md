# Cached-tail versus fresh replanning control

**Completed and independently audited 9 November 2026:24 successes, zero failures, zero invalid/unknown slots.** Both 16-command choices succeed in all three repeats on all four saved development starts. [Small completed evidence](evidence/completed-control.json), [terminal/health evidence](evidence/terminal-status.json), [frozen protocol](../../docs/REPLANNING_CONTROL_2026-11-09.md).

| Start | Finish old plan, 16 | Fresh plan, 16 | Earlier fresh plan, 32 |
| --- | --- | --- | --- |
| 206 | 3/3 success | 3/3 | 0/3 |
| 207 | 3/3 | 3/3 | 3/3 |
| 208 | 3/3 | 3/3 | 0/3 |
| 209 | 3/3 | 3/3 | 3/3 |
| Total | 12/12 | 12/12 | 6/12 |

The two16-command arms are the primary paired comparison. The historical column uses the same cached candidate 195 and three continuation streams from the completed pilot; it is a descriptive comparison with an earlier execution protocol. Every branch retains the original 500-command utility including the same 240-command prefix. Four starts are four development clusters, not 24 independent states. Zero observed success difference between the new arms does not establish population equivalence.

The earlier 32-command protocol deliberately matched the model's nominal forecast horizon. The native evaluation loop replans after 16. Reinstating that earlier feedback opportunity recovers the two previously failing starts here, even when using the fresh plan. This points to execution/replanning interval as a major explanation of the old failures. It does not establish a repair to predicted images or native scoring. Old-tail execution often completes sooner, but timing remains a diagnostic; the task utility was not changed to speed.

All 24 traces contact STOP and switch off, with no START contact or door opening. In206/208 the fresh16 arm first withdraws, then returns after feedback and switches off at 336/337. Old-tail 206 switches off at 259. Old-tail 208 switches off at 259/320/258 across streams 195/196/197, showing that even this alternative sometimes needs further correction. Successful starts 207/209 remain successful. [Actual-motion plot](../../outputs/replanning_final_2026-11-09/contact-distances.png) shows all 24 traces; dots are the analyst-only simulator switch-off events. No human or automated visual ratings were produced.

## Verification and limits

All 36 owned worker jobs (24 simulator, 12 model phases) and the coordinator/follower ended successfully. Independent audits check 7,655 full-episode commands: 5,760 exact frozen-prefix replays and 1,895 fragment/continuation commands matched against immutable32-row source arrays. All 48 reset/decision image/proprio checks recompute correctly. Nonimage state is exact and physics maximum difference is 0; RGB maximum is 1, with at most 45 changed channels at the decision boundary, within the unchanged prospective allowance. Earlier strict RGB qualification remains unpassed.

The implementation passed 52 CPU tests before launch; five targeted fragment/evidence tests pass after finalization. They reject stale inputs, wrong offsets/sources, excess budget and corruption of both receipt and trace that an independent source-array check can detect. The finalizer also independently rechecks legal image/proprio admission. The generated motion plot was visually inspected.

The old prediction was conditioned at 224 and nominally targets 256; the fresh prediction was conditioned at 240 and nominally targets 272. These are different future timestamps. This control supplies no shared-horizon predicted-versus-realized scorer comparison, and both new choices remain all-success. The next research design must align the forecast/action/execution contract and demonstrate a useful choice opportunity before requesting ratings or claiming a better judge. No additional states, task search or automatic expansion follows from this result.

## Execution records

- Source 899e277efb3fbd29908dc84598dae0caaf87779a; DGX run`outputs/replanning_control_2026-11-09/replan-01`, coordinator`replanning-control-20261109-01`.
- Started 13:59:04 UTC; coordinator finished 14:44:08 UTC (16:44 Jerusalem), elapsed 2703.48s≤10800s. Used 105 of 384 allowed new model queries; no prefix/proposal inference or retries. Every worker checked GPU idleness before launch. Final GPU 1/2 telemetry is 0MiB/0%, no listed compute apps.
- Local follower`replanning-follow-20261109-01` finished 14:44:55 UTC. Mirrors, remote audit and independent array analysis:`outputs/replanning_followup_2026-11-09/replan-01`. Export size 70,126,309 bytes; archive hash/size verified before safe extraction. Large private snapshots stay on DGX and never enter model inputs.
- Read-only finalizer:`finalize.py`; summary`evidence/completed-control.json`; illustration`outputs/replanning_final_2026-11-09/contact-distances.png`. The summary records finalizer/source-file hashes. Preserve raw data in ignored outputs; only small evidence is versioned.
- The completed contact-02 source result retains SHA256`6261586fe1dc30deb13adb3f9a0119ffd0c1174a7e512d1d6976ffb6f66fdc4b`. The completed 78- and 36-trial allocations remain untouched. No job from this control remains live; do not relaunch these IDs.
