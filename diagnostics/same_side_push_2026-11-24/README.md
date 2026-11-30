# Same-side pushes produced one corrected choice and one new mistake

**Does a more accurate forecast help the robot choose a plan that finishes?** This pilot checked whether the real early motion contains useful information for that choice. On eight fresh starts the commanded-motion forecast and the recorded step-32 camera views each selected **6/8** successful routes. The true simulator pose, scored with the same rule, selected **7/8**, the best possible on these starts. The simple forecast already had just one recoverable error. The registered threshold required two extra completions. The study stopped before Cosmos training, validation or held-out testing. [Frozen protocol](protocol.md) · [Results](results.json)

## What the comparisons revealed

| Start | Where the block started | Successful routes | Command forecast | Recorded camera | True early pose |
| --- | --- | --- | --- | --- | --- |
| 4500 | Centre | Both | Wide | Wide | Wide |
| 4501 | Centre | Wide only | Wide | Wide | Wide |
| 4502 | Centre | Both | Wide | Wide | Wide |
| 4503 | Centre | Both | Wide | Wide | Wide |
| 4504 | Edge | Tight only | Tight | Wide | Tight |
| 4505 | Edge | Wide only | Tight | Wide | Wide |
| 4506 | Edge | Neither | Tight | Tight | Tight |
| 4507 | Edge | Tight only | Tight | Tight | Tight |

Always choosing tight or always choosing wide gave 5/8 each. On the four starts with a sole winner, the commanded-motion and camera-based selectors each got 3/4, and the simulator-pose selector got 4/4. No branch touched the post before or at step 32, so the early-view comparison preceded every eventual collision. A pre-action forecast and a recorded early view answer different questions. Only the former is available to choose an action before executing it. [Sealed camera and pre-action choices](../../outputs/same_side_push_2026-11-24/sealed-choices.json)

![Paths from the two starts where the camera and commanded-motion rule chose different routes](same-side-paths.png)

- **4505, a useful switch.** The simple forecast chose tight, which hit the post on step 43. Both the camera and simulator pose favored wide, which finished with 9.3 mm left to the lane edge.
- **4504, a harmful switch.** Tight finished 5.8 mm inside the lane. Wide ended 2.9 mm outside. The camera estimated that the wide block centre was 1.55 mm *less* far out than tight at step 32. The simulator landmarks put it 5.52 mm *farther* out. Using those block poses alone with the camera-estimated post restored tight. Replacing only the post position retained wide. A separate check using the directly logged block centres also ranked tight first. This isolates the mistaken ranking to the early block-pose estimate for this comparison. [Saved-input comparison](disagreements.json)

## What qualified and why the pilot stopped

| Requirement | Observation | Outcome |
| --- | --- | --- |
| At least two tight-only and two wide-only starts | 2 tight-only, 2 wide-only, 3 both, 1 neither | Passed |
| Two extra completions over the best simple rule from recorded views | Recorded camera 6/8, best simple rule 6/8, maximum attainable 7/8 | Missed |
| Both markers detected in at least 15/16 endpoints, median error at most 5 mm | 16/16 detected, 1.27 mm median over 32 marker measurements | Passed |

All eight initial views and all eight pairs of early views were readable. The small overall median coexisted with a substantial error in one decision. On 4504 the tight and wide early centre estimates from the camera differed from the simulator-landmark estimates by about 32 and 25 mm respectively in the sideways direction. Scoring the exact early pose eliminates the single camera mistake on these starts. It establishes that the scorer *can* use this early information on this bank. It leaves the question of whether a learned forecast can deliver it open.

## Reproduction and scope

The pilot used the saved mirrorB tight and mirrorC wide action generators without modification. The eight starts cover every combination of bypass side, sign of initial block angle and near-centre versus edge placement. Near-centre placement was defined as 0–4 mm toward the bypass side. The edge range was 38–52 mm. Earlier commissioning cases 4400 and 4401 were kept out of the eight. The outcome required no block–post contact, staying on the counter, the trailing edge beyond 105 mm, and the final centre strictly inside the ±75 mm lane. At 4507 the wide route finished 0.040 mm outside the lane and retains the registered failure label.

Every paired start had identical initial physics and observations and an identical 64-command follow-up. We recorded simple choices before each rollout and scored the separate initial and early camera files before retrieving final outcomes. Four exact command replays reproduced the images and trajectories. Checks cover all 20 executions, 1,920 controls, and 48,000 physics substeps. [Source manifest](freeze.json) · [Independent checks](audit.json) · [Raw records](../../outputs/same_side_push_2026-11-24/pilot01/results)

For the next design, retain 4504 and 4505 as development checks. Test whether a camera measurement can preserve the *ordering of the two routes* when the block is close to the lane edge. A future independent comparison also needs more scenes in which the simple forecast can be beaten. Any refined reader or sampling design needs fresh evaluation before claiming transfer to better physical choices.
