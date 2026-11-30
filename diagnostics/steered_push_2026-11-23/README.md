# Steering created a real choice. The starting picture already identified the winner.

In eight fresh RoboCasa scenes, exactly one push finished in each scene. Left won four times and right won four times. A calibrated forecast predicted the difference between the pushes more accurately on **all eight starts**. Its average error fell from **24.0 to 6.5 mm** compared with a forecast based on the commanded motion. Both forecasts chose the successful route eight times. Simply steering away from the post in the starting picture made the same eight choices. This setup gives an example of a prediction improvement that leaves every action ranking unchanged. [Fresh results](results.json) · [Independent audit](audit.json)

## What the robot could choose

The robot used the same closed gripper, block, post, lane, finish criterion and continuous collision monitoring as in the [first push pilot](../obstacle_push_2026-11-23/README.md). The new alternatives steered sideways before the shared straight push. For each start we executed both alternatives from identical physics, robot state and camera images. Both had to bring the entire block past the finish line while staying on the counter and avoiding the post. The first 32 commands define the candidate and the next 64 are identical across the pair. All work was in simulation.

![Measured trajectories and final camera views of the two commissioning scenes](mirrored-pushes.png)

Commissioning used two separate, mirrored scenes. In version A the clear right route finished, while the mirrored left route cleared the post and lost contact before finishing. Version B made the markers readable from two front-facing cameras, but the clear left route clipped the post. Version C straightened at an intermediate point and produced the two opposite sole winners. On those two commissioning starts alone, we estimated the early centre displacement and rotation caused by each route. Then we locked the approach, cameras, scorer, predictor and eight fresh starts. All three versions and all twelve commissioning branches are retained. [A](mirrorA.json) · [B](mirrorB.json) · [C](mirrorC.json) · [Frozen configuration](freeze.json)

## Which information helped choose?

| Method | Early error in the difference between plans | Selected completions |
| --- | ---: | ---: |
| Always left or always right | — | 4/8 each |
| Steer away from the visible post | — | 8/8 |
| Forecast only straight motion for both plans | 59.2 mm | 4/8 |
| Forecast the commanded sideways and forward motion | 24.0 mm | 8/8 |
| Forecast sideways motion, forward motion and rotation calibrated on the two commissioning scenes | 6.5 mm | 8/8 |
| Score the recorded early camera views | — | 8/8 |
| Score the true early block poses | — | 8/8 |
| Best possible choice with both final outcomes known | — | 8/8 |

Uniform choice gives four expected completions. The straight forecast predicts identical poses for both alternatives, so the fixed tie rule picks left. Adding the commanded sideways motion changes four choices and all four changes turn a failure into a success. Calibrating the forecast changes zero choices relative to the commanded-motion forecast. Both use the same scoring rule. A person or robot with only the initial picture and the away-from-post rule can also get all eight right.

The error column measures how well each method predicted the difference between the two plans' block-end landmarks at step 32. We measured both ends in table coordinates and averaged the per-start root-mean-square error. Average error for a single plan's landmarks went from 32.2 mm (straight) to 17.7 mm (commanded) to 4.6 mm (calibrated). The calibrated forecast uses only the initial image and the known candidate identity at decision time. It transfers two measured displacement-and-rotation estimates from commissioning. It is a small physical predictor. Cosmos inference and training were conditional on finding room for a forecast to outperform the starting-picture rule. That condition failed, so this result supplies no Cosmos performance estimate. [Predictor parameters](calibrated.json) · [Prespecified comparison](protocol.md)

## What happened on the fresh starts?

| Start | Only successful push | Winning margin past finish | Losing push first hit post |
| --- | --- | ---: | ---: |
| 4410 | Left | 33.3 mm | Step 34 |
| 4411 | Right | 38.0 mm | Step 31 |
| 4412 | Left | 37.0 mm | Step 30 |
| 4413 | Right | 29.8 mm | Step 33 |
| 4414 | Left | 36.2 mm | Step 34 |
| 4415 | Right | 38.2 mm | Step 33 |
| 4416 | Left | 36.6 mm | Step 34 |
| 4417 | Right | 28.2 mm | Step 34 |

The forecast and the starting-picture rule had to choose before acting. Each branch wrote its forecast receipt before the first push command. A second, separate check scored recorded step-32 images and sealed all eight choices before retrieving the final outcomes. For two losing branches, collision had already occurred by step 32. The early-image result is therefore partly retrospective. The starting-picture and pre-action results are independent of that fact. [Sealed choices](../../outputs/steered_push_2026-11-23/fresh01/sealed.json)

Both physical markers were readable on 15/16 early endpoints, with a median visible-marker error of 0.85 mm. For the unreadable right push at 4416, the recorded-view scorer used the predefined straight-motion fallback and still chose left. It chose all seven winners where both alternatives were readable. Four exact-command replays reproduced the physics traces and images. The audit covered 1,920 fresh-study commands and 48,000 physics substeps, including those replays. [Archived branches and receipts](../../outputs/steered_push_2026-11-23/fresh01/results)

## What this tells us about the project question

Here the first improvement supplied a distinction the straight forecast lacked. The second substantially improved where the block was predicted to go, but the coarser forecast already ranked the two options correctly at every tested start. Eight starts in one setup establish this comparison, with no estimate of a general effect across tasks.

A sharper next test would compare **two routes on the same side of the post**, one tighter and one wider. Then the sign of the post position alone cannot pick between them. First demonstrate successes in opposite directions of that tradeoff on separate commissioning starts and check whether the simple geometric forecast and calibrated forecast actually disagree before spending on new evaluation scenes.
