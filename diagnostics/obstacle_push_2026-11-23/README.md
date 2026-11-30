# Both pushes hit the post at all eight starts

**The pilot found no successful push for a predictor to select.** In eight starting scenes we ran two different pushes from exactly the same state. All 16 made contact with the block, all 16 hit the post, and none moved the entire block past the finish line. Even perfect knowledge of both final outcomes gives zero completions. The predeclared stopping rule ended this study before Cosmos forecasting or predictor training. The broader question of when better predictions improve choices remains open. [Frozen experiment plan](../../docs/OBSTACLE_PUSH_EXPERIMENT_PLAN.md) · [Execution details](protocol.md)

![Original left-camera frames and measured paths for the two pushes at start 4100](push-example.png)

The figure uses the first planned start. The post has a green top, the block is orange, and the coloured dots on its top mark its two ends. The outlines at right use the recorded early pose and known block dimensions. The path follows the centre, while contact is measured over the whole block.

## What differed between the pushes?

The two plans aimed 10 mm to either side of the block's rear-face centre. Only their first eight alignment commands differed. Both then pushed straight ahead, receiving the same 64 follow-up commands after step 32. The side of contact affected rotation. At step 32 the two block orientations differed by 6.2° to 10.4° within a start, but their centres differed sideways by only 0.9 to 2.7 mm. All first post contacts occurred **after** that observation, between steps 34 and 49. Every block stayed on the counter and ended inside the marked lateral lane. The closest finish still left part of the block 4.6 mm short, and that push had already hit the post. [Per-branch physical measurements](audit.json)

| Start | First post contact, left / right (step) | Distance still needed at the finish, left / right (mm) | Early camera choice |
| --- | --- | --- | --- |
| 4100 | 38 / 39 | 88.6 / 81.7 | Right |
| 4101 | 36 / 38 | 57.9 / 88.0 | Right |
| 4102 | 38 / 34 | 93.9 / 75.9 | Left |
| 4103 | 39 / 38 | 33.9 / 53.4 | Right |
| 4104 | 40 / 41 | 74.2 / 4.6 | Right |
| 4105 | 36 / 39 | 96.5 / 95.4 | Right |
| 4106 | 46 / 49 | 5.2 / 32.3 | Left |
| 4107 | 39 / 38 | 75.2 / 84.8 | Right |

## What did each qualification check show?

| Check | Frozen requirement | Result |
| --- | --- | --- |
| A choice can help | At least two left-only and two right-only starts | 0 left-only, 0 right-only, 0 both, 8 neither |
| Reading the actual early image can improve the choice | At least two extra completions over the strongest simple rule | 0/8 with the recorded image. Either fixed side, uniform choice in expectation, straight translation, the turn-away rule, exact early simulator poses and the best achievable choice all scored 0/8. |
| Camera sees the early differences | Read both markers in at least 15/16 endpoints, with median error at most 5 mm | 8/16 readable. Among those eight, median error was 1.33 mm across the 16 visible landmarks. Worst error was 2.52 mm. |

Both initial landmarks and the post were readable at every start. By step 32 the reader lost the rear marker on every left push and retained both markers on every right push. Every left push therefore received the predeclared straight-motion fallback. All eight starts count in the completion result. Zero starts had two readable alternatives, so there is no estimate for the fully visible subset. Exact simulator poses bypass the camera but still cannot select a successful outcome here. [Choices, scores, readout coverage and replay results](results.json)

## How the comparison was checked

- The setup used a RoboCasa kitchen with a 70 g block and a fixed post. Commissioning on two separate starts required explicit block inertia, adjustment of the initial hand pose and camera angle, and a fixed pre-action projection. Three early setup attempts stopped before pushing. Four commissioning pushes ran. All commissioning records were kept separate from the pilot. [Setup records](../../outputs/obstacle_push_2026-11-23)
- The [source and thresholds](freeze.json) were frozen before the eight pilot starts. Initial physics, three camera images and robot observations matched within each pair. Every pair had identical forward and follow-up commands. Four recorded-command replays exactly reproduced the original images and task traces. All 20 pilot executions finished. An additional audit checked 1,920 commands and 48,000 physics substeps. [Execution receipts and raw traces](../../outputs/obstacle_push_2026-11-23/pilot01/results)
- A separate retrieval containing only early observations and calibration produced the eight camera choices before the final outcomes were retrieved. The full audit reproduced the same choices byte for byte. The untrained simulator-pose scorer was evaluated separately. The saved starting observations and 32-command prefixes from commissioning passed the project's input-format check. Full inference on this new instruction was never tested. [Sealed choices](../../outputs/obstacle_push_2026-11-23/camera-only/choices.json)

## What to test next

First establish that the robot can drive this block around the post. Commission one deliberately offset approach on each of two mirrored starts, with a large enough sideways movement for the whole block to clear the post before the shared straight push. Run both alternatives at each start and look for a left-only and a right-only success. Position the markers or camera so both alternatives remain measurable. If that works, lock the design and test fresh starts against the same current-geometry rule. A simple rule that already chooses every success would still leave no room to measure an advantage from forecasting. This is a proposed new setup. The conditional training, validation and held-out runs from this pilot remain unstarted.
