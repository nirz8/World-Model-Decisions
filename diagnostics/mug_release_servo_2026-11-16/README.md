# Mug release with shared pose withdrawal 16 November 2026

**A fixed inward release matches the best possible choices in this development bank. Do not train a selector on these cases to claim prediction benefit.** The24 primary comparisons finish16 native successes/8 failures/0 unknown/0 invalid. Two predetermined technical repeats also succeed and exactly reproduce their full command/task paths. They are not independent trials. Both cohorts are closed.

| Choice rule | Native successes out of8 states |
| --- | --- |
| Release here |5|
| Lower first, then release |5|
| Move inward, then release |6|
| Outcome-informed best candidate per state |6|
| Actual32-step future plus fixed geometric score |6|
| Actual64-step future plus identical score |6|

Uniform choice has expected16/24 success; leave-one-origin-out best-fixed selection gives5/8. The best-fixed6/8 result and outcome-informed ceiling are descriptive on these same eight related states, not a held-out success claim. There are four origin clusters, two related grasps each. Native state-dependent headroom above the fixed inward plan is zero, failing the prospective minimum two-rescue/two-origin screen.

| Origin | Grasp | Here | Lower | Inward |
| --- | --- | --- | --- | --- |
| 218 | rim | yes | yes | yes |
| 218 | handle | yes | yes | yes |
| 219 | rim | no | no | no |
| 219 | handle | yes | yes | yes |
| 220 | rim | no | no | no |
| 220 | handle | yes | yes | yes |
| 221 | rim | no | no | yes |
| 221 | handle | yes | yes | yes |

At221 rim, inward succeeds while both alternatives fail. This establishes that a release motion can matter, but always-inward already captures the benefit. At220 handle all three are native-positive; here/lower fail the separately frozen upright-quality diagnostic, while inward passes. Secondary usable completions are4/8,4/8,6/8 respectively. Native-positive tilted placements remain positive. No success criterion changed.

## Commands and continuation

Each branch exactly replays384 recorded commands and is independently admitted at0/96/192/384. The32-command candidate first holds16 commands while requesting no displacement/15mm down/30mm inward, then opens16 commands. All opening schedules are identical. These are requested command-space displacements, with only a few millimetres of actual adjustment; do not claim that the mug moves the nominal15/30mm.

The shared continuation uses frozen416 hand pose/orientation,45mm lift for32 commands and a340mm outward target for152 commands, with zero gripper commands and six-axis action cap0.3. It uses current robot pose; numerical feedback commands can differ across candidate paths. The outward direction is inherited from the privileged placement prefix, so camera-only end-to-end deployment is not qualified. Native600-action utility includes the full prefix. First native success ends execution; actual endpoints after that are unavailable, not padded. All32/64 future endpoints are available here.

The [first26-slot literal-tail cohort](../mug_release_opportunity_2026-11-16/README.md) remains0/24 primary native success with inadequate hand clearance. This cohort changes only that continuation. Achieved final rise is44.55–45.22mm and outward motion182.92–340.01mm; native-positive trajectories stop on first success before full target convergence. The two unrecovered rim states at219/220 still fail despite sufficient hand clearance.

## Preserved gate and numerical audit records

Both initial servo calibration branches succeed natively and exceed180mm outward/25mm rise. The original coordinator stops because221 handle reaches native success before satisfying the extra150mm full-target-error check. That failed gate/coordinator remains failed. A separately hashed, pre-remaining-outcome amendment allows only24 unrun slots under exactly the same source, plans, gains, utility and controller. No calibration trial is repeated or replaced. The amendment and initial closing digest are preserved in [the independent report](evidence/final-report.json).

The first host-side controller arithmetic audit also records a1.24e-17 discrepancy against the simulator-container runtime. This is cross-runtime floating arithmetic, not a changed physics tolerance. [The numerical note](evidence/audit-numerics-note.json) preserves the failure and specifies1e-12 normalized-command absolute tolerance only for recomputing servo arithmetic. The maximum discrepancy over all commands is5.44e-17. Frozen prefix/decision commands and entire same-runtime technical repeats remain exact; the1e-10 physics admission threshold stays unchanged.

## Independent closure and next experiment

Verified **13,682 source/controller commands**,104 restored-state admissions,662 legal bundles and3,698 gripper accumulator transitions. Independently recomputed all native distances/predicates, episode clocks and first-success stopping; both entire-path repeat controls are exact.57 source/233 input hashes and20 previous diagnostic hashes pass. Raw output footprint356,878,353bytes, below2GiB; compressed reference storage is bounded in every worker. All28 owned jobs terminal:27 succeeded and the preserved calibration coordinator failed. Selected GPUs1/2 idle with no listed compute processes at closing. Simulator-job time1568.47s, initial coordinator63.30s and continuation778.75s. The152 workspace tests and600-command fake-worker checks pass. There are **zero new predictor/Cosmos/scorer/judge calls, weights, training or downloads**.

Across both cohorts:52 simulator executions (48 primary comparisons and four replays),29,282 audited commands,208 admissions and55 terminal owned jobs;54 succeeded and one preserved calibration coordinator failed. These are eight development states, not52 independent research cases.

The [concrete predictor study](../../docs/MUG_RELEASE_PREDICTOR_STUDY_2026-11-16.md) specifies an ordinary physical dynamics predictor with paired action-effect supervision, a held-out forecast-improvement gate, fixed physical scoring and strong fixed/geometry/direct-outcome baselines. The immediate prospective allocation is only eight fresh, predeclared varied release starts and24 candidate branches, using pose-servo candidate targets with measured attainment. Train only after showing opportunity beyond a fixed correction and qualifying the current-state/perfect-future readouts. The subsequent16-train/4-validation/8-test-origin84-branch learning pilot remains unrun. Old open/hold comparison and all prior allocations remain paused/closed; no automatic third cohort, new state or training follows this report.
