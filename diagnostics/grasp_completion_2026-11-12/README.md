# Completed rim/handle full-task continuation comparison

**The targeted grasps do not improve full-task completion over the ordinary original in this four-start bank.**
Ordinary original completes 3/12, equal-time original+hold
3/12, rim 0/12 and handle
0/12. All36 new trials and12 cached references are valid,
with no unknowns, invalids, retries or replacement cases. The short-grasp
success result remains preserved; it is separate from eventual completion.

[Frozen protocol](../../docs/GRASP_COMPLETION_2026-11-12.md),
[execution snapshot](evidence/protocol.json), [independent audit](evidence/terminal-audit.json),
[full analysis](evidence/final-report.json),
[actual-picture inspection](evidence/inspection-and-checks.json),
[source/input inventory](evidence/allocation.json).

![Native task completion comparison](evidence/comparison.png)

## Native completion results

Each cell is successes among continuation seeds195/196/197; seeds share one
origin and are not three independent initial states. All four origins remain.

| Start | Ordinary original | Original + hold | Rim target | Handle target |
|---|---|---|---|---|
| 218 | 0/3 | 0/3 | 0/3 | 0/3 |
| 219 | 3/3 | 3/3 | 0/3 | 0/3 |
| 220 | 0/3 | 0/3 | 0/3 | 0/3 |
| 221 | 0/3 | 0/3 | 0/3 | 0/3 |
| Total | 3/12 | 3/12 | 0/12 | 0/12 |

Per-stream outcomes below include the exact stopping action index in parentheses.
A no is a measured native failure at600; every yes stops at first native success.

| Start | Plan | Seed195 | Seed196 | Seed197 |
|---|---|---|---|---|
| 218 | Ordinary original (cached) | no (600) | no (600) | no (600) |
| 218 | Original + hold | no (600) | no (600) | no (600) |
| 218 | Rim target | no (600) | no (600) | no (600) |
| 218 | Handle target | no (600) | no (600) | no (600) |
| 219 | Ordinary original (cached) | yes (279) | yes (276) | yes (279) |
| 219 | Original + hold | yes (329) | yes (330) | yes (327) |
| 219 | Rim target | no (600) | no (600) | no (600) |
| 219 | Handle target | no (600) | no (600) | no (600) |
| 220 | Ordinary original (cached) | no (600) | no (600) | no (600) |
| 220 | Original + hold | no (600) | no (600) | no (600) |
| 220 | Rim target | no (600) | no (600) | no (600) |
| 220 | Handle target | no (600) | no (600) | no (600) |
| 221 | Ordinary original (cached) | no (600) | no (600) | no (600) |
| 221 | Original + hold | no (600) | no (600) | no (600) |
| 221 | Rim target | no (600) | no (600) | no (600) |
| 221 | Handle target | no (600) | no (600) | no (600) |

| Plan | Reference | Paired wins/losses/ties | Mean difference | Origin-bootstrap95% interval (pp) |
|---|---|---|---|---|
| Rim target | Ordinary original (cached) | 0/3/9 | -25.0 pp | [-75.0, 0.0] |
| Rim target | Original + hold | 0/3/9 | -25.0 pp | [-75.0, 0.0] |
| Handle target | Ordinary original (cached) | 0/3/9 | -25.0 pp | [-75.0, 0.0] |
| Handle target | Original + hold | 0/3/9 | -25.0 pp | [-75.0, 0.0] |

Intervals resample the four originating states, preserving correlated seeds and
candidates. They are conditional descriptive intervals for a small, previously
inspected development bank; they do not establish population equivalence,
robustness or held-out generalization.

## What ran

The user authorized the full task after both explicit grasps rescued the three
missed short-grasp states. Reuse exact96-command prefixes and frozen96-command
arrays from the prior successful calibration. At192, admit reset/96/endpoint
state and images against the archived plan references. Continue with the same
installed BF16 Cosmos Torch reference, five joint denoising steps and16 actions
per32-action proposal, the same fixed continuation seed reset at each query.
Every scripted action counts toward the unchanged600-action native budget;
there is no extra time for targeting. The final remainder is8 actions.

The ordinary original reference executes32 actions after96 and resumes feedback
at128; its12 completed outcomes are reused, not rerun. The new original+64-hold
control instead resumes at192, matching both scripted grasp durations. Report
both comparisons: the hold control must not silently replace the original.

The grasp proposer uses privileged simulator geometry. Its exact arrays are
supplied diagnostic alternatives; the continuation model receives only legal
RGB/proprio and the canonical instruction. No object pose/contact/outcome truth
enters it. No grasp point, orientation, duration, controller gain, seed or task
utility was tuned after outcomes. No new states, weights, training or generic
visual judges were used.

## Where later failures occur

All24 targeted trials reproduce the short-grasp result at192:8/8 final
finger contacts, no counter contact and43.64–59.62mm mug lift from96.
The later task outcome is therefore distinct from failure to pick the mug up.

The following are factual trace diagnostics; none replaces native completion.
"Lost contact" refers specifically to the native both-finger contact proxy.
It alone does not prove release or a dropped object. Actual views and object/
fixture/hand measurements must support any physical interpretation.

| Plan | Contact at192 | Native failures | Failed: first contact loss by208 | Failed: never in placement region | Failed: reached region without completion |
|---|---|---|---|---|---|
| Rim target | 12/12 | 12 | 4 | 11 | 1 |
| Handle target | 12/12 | 12 | 6 | 11 | 1 |

Two targeted trials briefly enter the native placement region without
completing the simultaneous hand-withdrawal condition:220 rim seed195 and221
handle seed197. The latter ends with the hand55.86cm away and the mug centre
42.196mm from the target,2.196mm beyond the frozen40mm XY limit. Its final
height is inside the native bound and machine contact is true. This is a
near miss, not a claim of continued holding. The original native label remains
false; no spatial tolerance is relaxed to improve the score.

The analysis preserves per-command object/hand distances, fixture contacts,
first placement-region entry, final facts and terminal tilt as a separate quality
diagnostic. Under the unchanged native rule, region entry requires XY<4cm and
absolute Z<10cm; completion also requires the hand>25cm away. A tilted native
positive stays positive; tilt never retrospectively changes utility. See the
inspection notes for physical observations and their limits.

## Audit and cost

Execution source `10f4e2af84f269f62f587c6c14b055b87e7dd9cc`. Coordinator finishes
2026-11-15T13:19:12.253636+00:00 UTC, 2026-11-15 15:19:12 IST local.
All49 registered jobs succeed and terminate:36 simulators,12 model phases and
one coordinator. Selected GPUs1/2 are idle at the terminal audit.

- 20,786 new commands and 6,234 archived commands
  independently match source arrays and unchanged native success/timing telemetry.
- Local NumPy independently checks 27,020 command slices and
  27,068 native predicates directly from recorded
  object/target/hand positions; maximum distance discrepancy
  0m.
- 108 reset/96/192 state-image admissions are recomputed under unchanged
  tolerances; private/proprio/physics and image differences are retained explicitly.
- All 885 continuation query/input/output/seed links and first16/final8
  command slices are audited; no privileged reference bind reaches the model.
- 139 source and 241 input hashes pass, with14 earlier-result
  and30 preserved-failure hashes unchanged.
- 184,391,359 compressed private reference bytes pass file/decompression checks.
- Model-GPU jobs total 10900.69s <=21600s, simulator-GPU jobs
  10310.65s <=25200s; overlapping roles make these aggregate job times,
  not elapsed wall time. Coordinator 10999.95s <=18000s.
- Before launch,128 CPU unit tests,13 candidate-contract diagnostics and the
  CPU600-command/26-receipt worker/auditor fixture pass. The fixture uses no physics/model.

[Private export manifest](evidence/export-manifest.json): 744,681,951 bytes,
10099 regular files, SHA256 `b5a8b63c3beb8d7d6744153185c91075d430bd96a0ae2b84e544322ccf6e42e0`. Hash and size
are verified before safe extraction. Raw arrays, states and actual images stay
private/ignored in `outputs/grasp_completion_2026-11-12/mirror` and on DGX.

## Meaning and limits

The best observed per-start plan mean in this retained bank is
25.0%; utility-informative origins are
[219]. This is an analyst hindsight description of
the saved outcomes, not a deployable selector or a population bound.

This compares eventual outcomes of supplied grasp alternatives plus the same
continuation policy. A better initial grasp can still be undone by subsequent
actions. The experiment does not isolate target location from wrist orientation,
path, timing or handoff distribution. It does not establish a deployable proposer
or an improvement in the learned predictor, and it does not compare future-based
plan selection. Intended native equivalence of the installed reference profile remains a
working assumption; this batch does not qualify it. The96-command scripts are
outside the native32-command forecast contract; any later forecast/action/continuation comparison needs an explicit,
matched design and separate allocation. All joint continuation outputs remain
archived; no separate forecast or scoring experiment was run.

This allocation is closed. No further model/simulator calls, tuning, retries,
replacements, new states or campaign are allocated by this report. Earlier banks
and every old setup failure remain preserved.
