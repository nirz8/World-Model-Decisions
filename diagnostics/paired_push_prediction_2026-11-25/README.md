# Does correcting a block forecast improve the push a robot chooses?

**On 16 fresh starts, correcting the forecast increased successful choices from 10 to 14. Four switches rescued a push and none lost one. The simple command forecast made the same 16 choices as the corrected model and also reached the best possible 14.**

This experiment tests the project question on a physical choice between a tight and a wide push around the same post. Both pushes get the same 64 commands after the initial 32. A tight push can hit the post. A wide push can carry the block outside the finish lane.

On eight earlier starts, substituting the actual block motion for the forecast helped only when the chooser received both where the block would go and how the two pushes differed. This time, the robot must estimate both before it acts. A small model learns those corrections from the eight earlier starts, using the starting camera view and planned direction. It adjusts the physical pose read from Cosmos's generated images. The checkpoint, generated pictures and rule for scoring a pose stay fixed. [Earlier finding](../native_action_forecast_2026-11-24/README.md) · [Prospective protocol](protocol.md) · [Fitted coefficients](model.json)

## Choices sealed before execution

All 96 predicted block poses were readable on the 16 new starts. The corrected chooser switched nine choices relative to raw Cosmos. It chose wide on all eight centre starts and tight on all eight edge starts, exactly matching both the commanded-motion chooser and the pose model fitted without generated pictures. The DGX verified the choice file at 08:51:47 UTC before the first push. [Sealed forecasts, per-plan scores and choices](../../outputs/paired_push_prediction_2026-11-25/sealed-choices.json) · [Execution receipt](../../outputs/paired_push_prediction_2026-11-25/rollout-receipt.json)

## What changed on independent starts?

| Information used by the chooser | Mean block endpoint error | Error in the difference between pushes | Completions |
| --- | ---: | ---: | ---: |
| Raw Cosmos | 51.8 mm | 7.73 mm | 10/16 |
| Correct only the shared block pose | 6.1 mm | 7.73 mm | 12/16 |
| Correct only the difference between pushes | 51.8 mm | 6.25 mm | 13/16 |
| Correct both | 5.9 mm | 6.26 mm | **14/16** |
| Starting view and commanded motion | 19.0 mm | 5.01 mm | **14/16** |
| Starting view and commanded motion, fitted on the same eight starts | 5.4 mm | 6.17 mm | **14/16** |
| Direct chooser trained on the same eight final-outcome pairs | — | — | 13/16 |
| Always tight / always wide | — | — | 10/16 / 13/16 |
| True step-32 block pose, supplied after execution | 0 mm | 0 mm | 13/16 |
| Best attainable outcome across both pushes | — | — | **14/16** |

The correction reduced absolute error on all sixteen starts. Its estimate of the difference between routes improved on nine. The raw scorer's median advantage for the top route was just 0.14 mm and the three sampling seeds disagreed on nine starts. After both corrections the median advantage was 9.70 mm and the seeds disagreed on one start. The two fitted pose forecasts, with and without generated views, differed by just 1.6 mm per landmark on average. All these measurements use forecasts produced before execution.

Four starts had only a successful wide push (4601, 4602, 4609, 4610), one had only a successful tight push (4605), nine had two successes and two had none. The corrected chooser fixed 4601, 4602, 4605 and 4609. Five other switches exchanged one success for another. The gain over raw Cosmos was 25 percentage points. The prespecified paired bootstrap interval was +12.5 to +37.5 points, resampling the two starts within each of eight fixed design cells. Only four starts changed success. As a small-sample sensitivity check, the two-sided exact sign test on those four gives p = 0.125. The range of effects across other tasks and layouts remains open.

The absolute error is the average distance of the two block landmarks from their true positions across plans, samples and starts. The difference error compares the predicted wide-minus-tight landmark displacement with the actual difference at that start. It takes the root mean squared distance across the two landmarks, then averages across matched seeds and starts. All sixteen starts enter both error measures and the result. [Every outcome and paired comparison](results.json) · [Fitting and scoring](forecast.py) · [Outcome and pairing audit](evaluate.py)

![Forecast error and selected push at each of the sixteen starts](decisions.png)

## Why perfect early information could still lose

At 4605 only tight succeeded. With the true step-32 pose, the scorer estimated that the wide push had 3.6 mm of lane clearance and the tight push would clip the post by 0.4 mm. The tight push cleared the post. The wide block continued drifting sideways during the shared follow-up and finished **1.5 mm outside** the lane. Substituting the exact post position also ranked wide first. This is a measured failure of the scorer's straight-line projection from an early pose. The corrected forecast happened to choose tight here even though the perfect early pose selected wide. [Per-route clearances, collisions and final lane margins](score-diagnosis.json)

## What the next experiment can distinguish

In this distribution a simple rule reached every available success by choosing wide near the centre and tight near the edge. The experiment establishes a gain over raw Cosmos and zero additional completions over that rule. The two regions sampled were 0–4 mm and 38–52 mm from the lane centre. The middle region gives us a way to test whether predicting how the block responds to contact can add a decision that the simple rule misses.

As a design check, we took the eight development views and moved their measured block and post sideways together on paper, leaving each view's block angle and block-to-post distance fixed. At 30 mm, the simple command forecast chose tight and the fitted motion forecast chose wide on seven of eight geometries. This calculation uses no new rendered view or physical outcome. It finds a region of genuine disagreement for these two rules. Fresh Cosmos views and real push outcomes are needed to adjudicate it. [Development-only calculation](boundary.py) · [Rankings over the offset grid](boundary.json)

The next experiment should use eight fresh starts with a 28–31 mm offset, balanced across bypass side and orientation. Freeze choices from all the same methods, including the fitted predictor that uses no generated images, before executing both pushes. Keep every start, even when the methods agree or the two pushes tie. Count the sole winners and the fixes and breaks relative to the command forecast. A gain here would specifically support transfer near the point where the ranking changes. A further claim about the value of generated views requires a gain over the fitted predictor that uses only the starting view and commands as well. The 32 physical runs for the current test have finished.

## Reproducibility

The audit matched every staged starting observation and physics hash to both executions, all 32 executed command prefixes to their scored plans, and both 64-command continuations within each pair. It recomputed all 32 native outcomes from 3,072 command steps with 25 physics substeps apiece. The 16 initial contexts and 96 conditional forecasts used the recorded seeds, denoising steps and action conditions. The held-out starts share the same simulator, route definitions and camera setup as the eight development starts. [Staging scripts](stage.py) · [Seal verification before physical execution](run_outcomes.py) · [Physical run log](../../outputs/paired_push_prediction_2026-11-25/rollout.log)
