# When does better contact prediction help the robot choose a push?

At the original 75 mm finish limit, the more accurate forecast rescued three choices. At 70 mm it rescued one. At the primary **60 mm** limit it rescued **zero**. The forecast itself was identical in all three comparisons. What changed was whether its extra accuracy could distinguish a push that would finish from one that would fail.

At 60 mm only four of the 16 starts admitted a successful push, and tight was the sole winner on all four. The side-aware forecast, the simpler symmetric forecast, the direct clearance chooser, and always choosing tight each got all four. The uncorrected Cosmos forecast got one. Correcting the raw prediction therefore still mattered within the forecasting pipeline. Adding the more accurate side-specific correction gave no further completion at this width.

![Outcomes of both pushes on every start and width. Outlines show where adding side-specific contact prediction rescued a choice.](which-push-finishes.png)

## What happened to the same 16 decisions?

Each limit is the distance allowed on **either side of the lane centre**. Each cell below counts completed starts out of 16. The best attainable count credits a start whenever either recorded push finished. The direct chooser predicts the final post clearance, finish-line clearance and sideways position from the starting view and commands. It receives the same requested lane width as the forecast scorer.

| Lane limit | Raw Cosmos | Symmetric forecast | Side-aware forecast | Direct chooser | Keep original side-aware choices | Always tight | Always wide | Best attainable |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 75 mm, original | 8 | 8 | **11** | 11 | 11 | 10 | 7 | 11 |
| 70 mm | 7 | 10 | **11** | 11 | 11 | 10 | 5 | 11 |
| 65 mm | 2 | 8 | **8** | 8 | 8 | 8 | 0 | 8 |
| **60 mm, primary** | **1** | **4** | **4** | **4** | **4** | **4** | **0** | **4** |
| 55 mm | 0 | 0 | **0** | 0 | 0 | 0 | 0 | 0 |

The side-aware command-only forecast, a direct clearance-difference model refitted on development data per width, and scoring the actual step-32 poses in hindsight each also attained the best count at every width. The forecast with generated images and the reusable direct chooser made two different choices at 60 mm, both on starts where neither push succeeded. Keeping the side-aware choices made for the original 75 mm goal reached the best possible count at every tested width.

| Lane limit | Tight alone works | Wide alone works | Both work | Neither works | Choices changed by the better forecast | Fixed / broken |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 75 mm | 4 | 1 | 6 | 5 | 5 | 3 / 0 |
| 70 mm | 6 | 1 | 4 | 5 | 4 | 1 / 0 |
| 65 mm | 8 | 0 | 0 | 8 | 3 | 0 / 0 |
| **60 mm** | **4** | **0** | **0** | **12** | **2** | **0 / 0** |
| 55 mm | 0 | 0 | 0 | 16 | 0 | 0 / 0 |

At 60 mm the better forecast differed from the symmetric one on 4901 and 4909. Both pushes hit the post on both starts. Rescoring the better forecast for 60 mm also changed two choices relative to keeping its original 75 mm picks, on 4905 and 4913. Both routes failed the narrower goal at both starts. All three primary paired comparisons had zero fixes and zero breaks. Resampling the eight mirrored geometries gives a descriptive 95% interval of [0, 0] percentage points for each difference because every observed difference was zero. These data provide no estimate of how often an unseen geometry would separate the methods.

## Why the accuracy gain stopped helping

- **At 4913 the successful push disappeared as the lane narrowed.** Tight hit the post. Wide cleared it by 5.54 mm and finished 65.67 mm from centre. At 70 mm the symmetric forecast chose tight and failed. The side-aware forecast chose wide and finished. At 65 mm even the wide push missed the goal. A perfect forecast could earn no completion there.
- **At 4904 the simpler forecast became good enough.** Tight finished 58.74 mm from centre. Wide finished 98.06 mm away. At 75 mm the symmetric forecast preferred wide. At 70 mm its own wide prediction was already far enough out to make it prefer tight. Both forecasts then chose the winner. The same switch occurred at 4912 at 70 mm.
- **The strict threshold matters.** Three of the four primary successes finished within 0.38 mm of the boundary. Tight at 4912 cleared the post but finished 60.018 mm from centre and counted as a failure. All native thresholds were applied at full precision. These are local simulator results.

For two fixed trajectories, each route that avoids the post, stays on the table and clears the finish line has a single minimum lane requirement set by its final distance from centre. As a centred lane narrows, a route can drop out only once. Two original successes can become a real choice, as happened at 4902, 4906 and 4910 at 60 mm. An original tight-only success can never become a wide-only success by narrowing this same lane. In this bank the original chooser already preferred tight on all three newly decisive starts.

## Next decision

The experiment identifies two distinct ways a verified forecast improvement can stop paying off. A coarser forecast can already place the risky route outside the new goal, or both available routes can fail. With this pair of pushes, changing the centred width never required the original side-aware chooser to earn an additional completion by adapting. The direct baseline matched its ceiling across all widths.

The next informative comparison would move an equal-width finish target sideways. First use only development trajectories to choose two target locations, and check whether the same starting state actually requires tight for one target and wide for the other. Freeze the locations before testing on separate starts. Give both the forecast scorer and the direct chooser both targets. Measure how often changing the goal correctly changes the choice, and whether either method gains completions over simply retaining its old choice. This tests reuse of physical predictions under changed goals when adaptation has a measurable payoff.

## Record and checks

This is a retrospective regrading of 32 completed simulated pushes at 16 starts (eight mirror pairs). The earlier 75 mm results were known. We fixed the primary width, the four comparison widths including the original, the scoring rules and the fitting split before computing the new grades. All before-action choices were sealed first. Both routes at a start shared the same starting observation and last 64 commands. The numerical goal was supplied to the scorer. The saved camera views show the original painted lane. The lane markings have no physical contact, so these trajectories answer the changed success criterion for fixed actions.

We reused all three archived Cosmos samples per plan, all 96 of which were readable. The symmetric and side-aware forecasts previously measured 7.51 and 2.09 mm error, respectively, for the difference in sideways motion between mirrored wide pushes. Only the lane margin in their common scorer changed. The direct models used the same 16 development starts (4800–4815), the same side-aware initial features, and privileged final outcome measurements as training targets. All 16 separate evaluation starts (4900–4915) stayed out of fitting. New collection and model generation were unnecessary.

The audit reproduced all 32 original native outcomes, archived forecast scores and route choices, and the original direct margin predictions. It matched the action prefixes, starting observations and paired continuations. All 160 width-specific route grades agree between raw 96-step trajectories and archived physical summaries. All 32 routes stayed on the table and crossed the finish line. Regrading the same pushes five times supplies 16 paired decisions per width.

[Prespecified protocol](protocol.md) · [Sealed choices and direct model coefficients](choices.json) · [Per-start margins, outcomes and paired comparisons](results.json) · [Scoring and checks](study.py) · [Original side-aware experiment](../side_contact_push_2026-11-25/README.md)
