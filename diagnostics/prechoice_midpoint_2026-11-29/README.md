# Can the robot predict the shared finish shift before choosing a push?

**Yes for a repeatable part of the motion. Neither chooser anticipated the remaining miss at 5013.** The robot could use the initial block angle, its distance from the post and the bypass side to estimate how far sideways it would drift *after* the forecast image. Changing only that estimate reduced finish-midpoint error from 4.78 to 1.79 mm. The same scorer fixed eight wrong choices and broke none, going from 25 to 33 completions on 64 decisions. The strongest start-only chooser already achieved 33. The direct chooser made the same 64 choices as the improved forecast.

## Where better predictions helped

Each start offered two pushes. The robot saw their common approach through step 16 before choosing. We tested two predictions it could make at that time: where the average of the two pushes would be at step 48, and how far that average would move by the finish at step 96. The selected step-48 model used the starting geometry and observed hand motion. Both methods had the same real observations. The correction shifted both predicted finishes equally and kept their spacing, post and finish-line estimates, individual sample variation, scorer and goals fixed.

| Chooser or change | Mean finish-midpoint error | Successful decisions |
| --- | ---: | ---: |
| Existing start-only forecast | 2.01 mm | 33/64 |
| Existing forecast with camera contact | 2.15 mm | 31/64 |
| Predict step 48, then add average later drift | 4.78 mm | 25/64 |
| Same step-48 forecast, predict later drift from initial geometry | **1.79 mm** | **33/64** |
| Direct chooser with the same two-stage estimate | 1.79 mm | 33/64 |
| Recorded step-48 midpoint, predicted later drift (hindsight) | 0.78 mm | 34/64 |

Exactly one push succeeded on 24 decisions. Both succeeded on 10 and neither succeeded on 30, making 34 completions attainable. Compared with constant drift, all eight fixes were on the outer goal, at 5002, 5006, 5010, 5016, 5018, 5026, 5028 and 5030. The gain was 12.5 percentage points, with a descriptive paired 95% interval of 6.25 to 18.75 points. Against the *existing* camera-contact forecast there were two fixes (5017 and 5025) and zero losses. Against the start-only forecast there were two switches between equally successful or equally unsuccessful plans, and zero consequential switches. The corrected forecast reached 12 of 13 attainable completions in the balanced half and all 21 in the enriched half. [Paired results and case-level scores](tail-grade.json)

![Predicted and recorded finishes at 5002 and 5013, relative to the same outer lane](finish-positions.png)

At **5002** the average-drift rule put tight inside the lane and wide beyond it. The geometry-based rule anticipated inward drift, placed wide inside and chose it. Wide actually finished at 66.96 mm, inside the 65–75 mm lane. Tight stopped short at 61.49 mm.

At **5013** two errors added together. The model predicted a step-48 midpoint of **69.89 mm**, versus **66.73 mm** recorded. It then predicted a further **2.16 mm outward**, while the block moved **0.55 mm inward** on average. Its predicted finish midpoint was **72.04 mm**, versus **66.18 mm** recorded. Both choosers picked tight, which missed the lane by 0.64 mm. On this split, supplying either the recorded step-48 midpoint alone or the recorded later drift alone was enough to choose wide. Across both training splits, supplying the recorded step-48 midpoint to the geometry-based projection reached every attainable completion.

## What the other checks established

- **Directly learning a finish correction.** Model selection on the 16 development starts picked the initial geometry and observed block motion through step 16. On the 32 evaluation starts the forecast's midpoint error rose from 2.15 to 2.47 mm, taking it from 31 to 29 successes. The direct chooser remained at 29. At 5013 the learned correction moved inward in the right direction, but reached only 72.31 mm. Forcing in generated-image features recovered two losses relative to that fit and returned the forecast to 31. The stronger start-only baseline still reached 33. [Original protocol](protocol.md) · [Primary results](primary-results.json)
- **A genuinely better step-48 forecast.** Raw generated midpoints had 24.48 mm mean error. Correcting them by a development-average offset brought that to 3.69 mm. Learning from geometry and hand motion brought it to 1.50 mm. With constant later drift those methods scored 19, 25 and 25. With the geometry-based later drift the same three step-48 methods scored 19, 28 and 33. The improvement from 3.69 to 1.50 mm therefore yielded zero additional completions with one finish projection and five fixes with zero losses with the other. This comparison holds everything except the early midpoint and the later drift estimate fixed. [Horizon comparison](horizon-grade.json) · [Final projection comparison](tail-grade.json)
- **Contribution of generated images.** Both development-selected methods used the same step-48 estimate from geometry and hand motion. Forcing the best development model that included generated-image features into the same final scorer gave 31/64, losing two successes relative to the matched direct estimate. In the grouped check the image-assisted and direct estimates both achieved 47/96. The experiment establishes a benefit from a better prediction of physical motion. It supplies no incremental choice gain from Cosmos images over the strongest equally informed direct method.
- **Holding out each mirrored geometry.** We repeated the fitting and all model selection inside each of 24 folds. Each mirror pair was excluded from its own training. Across the same 48 saved starts, constant drift gave 35/96 and geometry-based drift gave 47/96 (12 fixes, zero losses, 48 attainable). The strongest direct start-only model also reached 47. Once again 5013 was the only remaining miss. This checks sensitivity to the training set and does not constitute a fresh collection. [Grouped horizon results](horizon-grouped.json) · [Grouped final projections](tail-grouped.json)
- **Moving the lane.** We integrated actual choice success over all goal centres from 55 to 75 mm, preserving the 5 mm half-width and counting each original start once. Predicting drift from geometry raised average successful coverage from 40.46% to 47.03%. The start-only forecast achieved 47.08%, the start-only direct chooser 47.14%, and 47.85% was attainable. The conclusion holds beyond the two original goal centres in this sensitivity check. [Goal interval and method](goal_sensitivity.md) · [Start and contact coverage](goal-results.json) · [Two-stage coverage](tail-goal-results.json)

## Limits and research conclusion

| Successes across 64 decisions | Offset-corrected Cosmos step-48 midpoint (3.69 mm error) | Learned step-48 midpoint (1.50 mm error) | Choices fixed / broken |
| --- | ---: | ---: | ---: |
| Average drift to the finish | 25 | 25 | 0 / 0 |
| Geometry-based drift to the finish | 28 | 33 | 5 / 0 |

The five additional successes amount to 7.8 percentage points (paired 95% interval 3.1 to 12.5). In the held-pair check the corresponding counts were 35→35 with average drift and 43→47 with geometry-based drift, four fixes and zero losses. The two goals and both mirrors of each geometry stayed together in the paired uncertainty calculation.

The first model selection and all later fits used development outcomes only in the 16/32 split. Each stage saved its evaluation choices before its grading step. The archive's outcomes were already known. The horizon test followed the unsuccessful direct midpoint fit, and the geometry-based drift test followed the weak result with constant drift. These comparisons explain a mechanism on saved runs. Fresh validation is needed for a general performance claim. All operations used local saved files. New collection remains paused. An independent implementation reconstructed the 96 trajectories, 192 route–goal outcomes, learned midpoints, drift, score calculations and paired result tallies. [Horizon protocol](horizon_protocol.md) · [Drift protocol](tail_protocol.md) · [Independent audit](audit.py)

For the project question, **the same improvement in an early forecast can be worth zero or five successful choices depending on how later motion is predicted**. It helps when it puts the final physical outcome on the correct side of the goal boundary. Here an equally informed direct chooser achieved the same final decisions, and the one remaining error survived both training splits. That is the limit of the evidence for an advantage from generated futures in this task.
