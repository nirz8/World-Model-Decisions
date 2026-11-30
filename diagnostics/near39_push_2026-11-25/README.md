# Can a forecast tell when tight wins and when wide wins?

**Corrected Cosmos picked the only successful route on four of the five starts where the choice mattered.** It identified both wide-only wins and two of three tight-only wins. Six starts allowed either push to finish and five allowed neither. The result was **10 completions out of 16**, with 11 attainable. Always tight reached 9 and always wide reached 8. A rule based only on the sign of the starting angle made the same sixteen choices.

[Clearances for every push (CSV)](clearances.csv) · [Clearance chart](clearances.png) · [Per-start forecasts, outcomes and comparisons](results.json)

## The mirrored pair the forecast missed

Starts 4812 and 4813 both had a −20° relative heading and a 23.5 mm sideways post separation. They differed in bypass side. The winning route reversed. The corrected forecast chose wide on both sides.

| Bypass side | Tight push | Wide push | Winning route |
| --- | --- | --- | --- |
| Right, 4812 | Cleared the post by 2.00 mm and finished 15.26 mm inside the lane | Cleared the post by 26.88 mm and finished 24.99 mm outside the lane | Tight |
| Left, 4813 | Hit the post | Cleared the post by 5.28 mm and finished 7.99 mm inside the lane | Wide |

The corrected forecasts put the wide push's block centre 74.73 and 74.78 mm toward the respective bypass sides at step 32. The true positions were 81.99 and 66.62 mm. The prediction separated the mirrored starts by 0.05 mm while the simulator separated them by 15.37 mm. Across all eight mirror pairs the corresponding mean absolute differences were 0.28 and 9.14 mm. The saved wide-push commands differ by only 0.29 mm in total sideways travel in the initial eight alignment commands on this pair. The remaining commands match after reflection to numerical precision. The measured hand paths differ by more than 1 mm sideways from step 6, first finger contact occurs at steps 11 and 12, and the actual block paths differ by more than 5 mm sideways by step 18. These observations locate the divergence around first contact. They do not identify a unique mechanical cause. [Mirrored path and command measurements](mirrors.json)

On 4812, the forecast expected tight to clip the post by 1.79 mm and wide to stay inside the lane by just 0.27 mm. Giving the same scorer the true step-32 block pose reversed its choice to tight. The scorer using the true early poses picked all five sole winners, including the opposite choice on 4813. That localizes the missed decision to a forecast error that was already consequential at step 32.

## What each chooser achieved

| Method | Tight-only correct (out of 3) | Wide-only correct (out of 2) | Completions (out of 16) | Mean endpoint error | Error in the difference between routes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Raw Cosmos | 3 | 0 | 9 | 53.64 mm | 10.96 mm |
| Correct shared pose only | 1 | 0 | 7 | 6.95 mm | 10.95 mm |
| Correct route difference only | 0 | 2 | 8 | 53.46 mm | 5.29 mm |
| Correct both | 2 | 2 | **10** | 4.92 mm | 5.27 mm |
| Commanded motion | 3 | 0 | 9 | 19.26 mm | 7.29 mm |
| Fitted motion using starting view and commands | 2 | 2 | 10 | 4.67 mm | 5.28 mm |
| Direct chooser / starting-angle rule | 2 | 2 | 10 | — | — |
| Always tight | 3 | 0 | 9 | — | — |
| Always wide | 0 | 2 | 8 | — | — |
| Same scorer given the true early pose | 3 | 2 | **11** | 0 mm | 0 mm |

Compared with raw Cosmos, correcting both components fixed 4805 and 4813 and broke 4812. This is a net gain of one completion. The fitted motion, direct chooser and single-angle rule matched corrected Cosmos choice for choice. Generated futures yielded zero extra completions over those alternatives on this grid.

## Every angle and distance

Each cell gives the native outcome for the two pushes. A sole winner means that only that push completed. On all six starts where both succeeded, the selected tight route had the larger minimum buffer across the post, lane and finish line. At 4803 and 4807 wide finished just 0.35 mm inside the lane. At 4811 and 4815 it finished 0.80 mm outside. Both near-boundary outcomes retain the original grading.

| Angle | Sideways separation | Right bypass | Left bypass | Corrected forecast for both |
| ---: | ---: | --- | --- | --- |
| -18° | 16.5 mm | Neither finishes (4800) | Neither finishes (4801) | Wide |
| +18° | 16.5 mm | Both finish (4802) | Both finish (4803) | Tight |
| -18° | 23.5 mm | Neither finishes (4804) | Wide only (4805) | Wide |
| +18° | 23.5 mm | Both finish (4806) | Both finish (4807) | Tight |
| -20° | 16.5 mm | Neither finishes (4808) | Neither finishes (4809) | Wide |
| +20° | 16.5 mm | Both finish (4810) | Tight only (4811) | Tight |
| -20° | 23.5 mm | Tight only (4812) | Wide only (4813) | Wide |
| +20° | 23.5 mm | Both finish (4814) | Tight only (4815) | Tight |

![Measured post and lane clearances, with the chosen push filled](clearances.png)

## Implication for the project question

The joint correction improved both accuracy and realised completions over raw Cosmos on this grid. The simple angle cue explains all of its choices, including its failure to reverse at 4812 and 4813. The saved trajectories locate a physical difference around first contact. The next test should ask whether predicting that contact response separately for each bypass side can recover the reversal. Train on separate mirrored starts, freeze both the predictor and a direct chooser given the same starting information, then test on fresh mirror pairs. The 4812/4813 pair is now diagnostic data.

## Background

The project asks when better predictions produce better physical choices. At 28–31 mm from the lane centre, a learned motion forecast beat commanded motion, but always pushing wide also reached every available success. Two earlier development cases near 39 mm had opposite winners. This comparison tests whether the pre-action forecast can identify both kinds of winner at one fixed offset. [Earlier results](../middle_lane_push_2026-11-25/README.md) · [Prospective design](protocol.md)

## Design

The block starts 39.0 mm from lane centre in all 16 scenes. Four angles measured toward the bypass side (−20°, −18°, +18°, +20°) are crossed with two sideways separations from the post (16.5 and 23.5 mm). The post is 90 mm ahead. Each of the eight geometries is mirrored left and right. Tight and wide use the same starting state and the same 64 follow-up commands. The 16 outcomes per selector describe this controlled grid in one simulated kitchen.

A forecast gives the chooser a block pose after the first 32 commands. The fixed scorer compares post clearance, lane margin and progress to the finish. The corrected Cosmos forecast uses the earlier eight-start fit to adjust both the average position and the difference between the two pushes. We retain raw Cosmos, each partial correction, commanded motion, the fitted motion forecast that uses only the starting picture and commands, the direct chooser and both fixed plans. A secondary angle-only rule chooses wide for a negative camera-measured heading toward the bypass side and tight otherwise. That rule was added after inspecting starting views, before executing either route, to test a simple explanation suggested by the two development cases.

## How clearance is measured

The post margin is the closest **surface-to-surface** clearance during all 2,400 observed physics substeps for a push. On contact we report the deepest signed native contact distance and the first contact step. Negative contact depths reflect the simulator's compliant contact solver. For contact-free runs we use the saved box corners and post geometry to bracket the true minimum 3D distance, and record the simulator's direct distance query alongside it. The final lane margin is 75 mm minus the absolute sideways position of the block centre. The finish-line margin is the final trailing corner's forward position minus 105 mm. Positive values mean clearance in all three columns. A small signed margin retains its original outcome. The minimum of these three margins is also reported as a descriptive measure of buffer. [Measurement code](measurement.py)

The simulator's generic distance query sometimes disagreed with the saved geometry. On the tight push at 4802 it returned −0.80 mm even though no contact registered. The geometric lower and upper bounds agreed at +8.35 mm. The [measurement audit](audit_geometry.py) independently reconstructs the projected hull from all eight corners at each substep. The raw query and the bounds are retained in the per-route results. In a separate instrumentation check, both pushes at 4800 were replayed with the preceding simulator worker and the logger removed. Commands, complete physics traces, observation hashes and outcomes matched byte for byte. The two replays are technical controls and contribute zero additional decisions.

The [pre-action choices](../../outputs/near39_push_2026-11-25/sealed-choices.json) were verified by the [simulator receipt](../../outputs/near39_push_2026-11-25/rollout-receipt.json) before the first route. All 96 generated endpoints were readable. All 32 executions passed the starting-state, command and success audits. The clearance cross-check covered 76,800 physics substeps. All 23 contact-free runs had independently bounded minimum surface gaps within 0.001 mm. The raw generic query differed by more than 1 mm on all 23. [Sealing and evaluation code](study.py) · [Run log](../../outputs/near39_push_2026-11-25/rollout.log)
