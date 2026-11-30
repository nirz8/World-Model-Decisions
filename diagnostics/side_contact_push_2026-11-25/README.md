# Can predicting the difference between left and right contact improve the robot's choice?

**The improved forecast rescued three choices and lost none on 16 fresh starts.** It predicted the difference between mirrored wide pushes with 2.09 mm mean error, down from 7.51 mm. With the same scorer, completions rose from 8/16 to 11/16. Five starts had only one winning push. The side-aware forecast picked it on all five. Six allowed either push to succeed and five allowed neither.

**The direct starting-state comparisons matter.** A chooser trained to predict final clearance differences from the starting view and commands made exactly the same sixteen choices. A chooser trained on binary completion also reached 11/16, differing only on two starts where both pushes succeeded. A physical predictor that used no generated views made the same sixteen choices. This demonstrates transfer from improved prediction to better decisions within the forecast-based pipeline. The generated images added zero completions over those alternatives in this test.

[Visual comparison of all eight mirror pairs](mirror-decisions.png) · [Per-start predictions, outcomes and physical measurements](results.json) · [All choices locked before execution](../../outputs/side_contact_push_2026-11-25/sealed-choices.json)

## A reversal on fresh starts

Starts 4912 and 4913 share a 39.92 mm offset, −19.11° relative heading and 25.02 mm lateral post separation, mirrored to opposite sides. The symmetric forecast estimated a −0.22 mm right-minus-left difference in the wide endpoint's sideways position. The side-aware forecast estimated +15.46 mm. The simulator measured +14.67 mm.

| Start | What the two pushes actually did | Symmetric choice | Side-aware choice |
| --- | --- | --- | --- |
| 4912, right bypass | Tight cleared the post by 1.67 mm and finished inside. Wide finished 21.54 mm outside the lane. | Wide, failed | Tight, finished |
| 4913, left bypass | Tight hit the post. Wide cleared it by 5.54 mm and finished 9.33 mm inside the lane. | Tight, failed | Wide, finished |

The third rescue was 4904. The symmetric forecast put the wide push at 73.28 mm sideways, just inside the 75 mm lane limit. The side-aware forecast put it at 82.10 mm and the measured early position was 80.48 mm. Tight finished and wide later finished 23.06 mm outside. Two other choice switches exchanged two failed pushes. The three fixes came from two of the eight mirrored geometries.

## How much of the improvement reached the decision?

| Before-action method | Mirror difference error at step 32 | Mean landmark error | Wide-minus-tight difference error | Completions |
| --- | ---: | ---: | ---: | ---: |
| Raw Cosmos | 7.50 mm | 53.27 mm | 11.43 mm | 8/16 |
| Earlier corrected Cosmos | 7.55 mm | 4.74 mm | 5.50 mm | 9/16 |
| Symmetric correction, matched training | 7.51 mm | 4.53 mm | 5.56 mm | 8/16 |
| Side-aware correction, matched training | **2.09 mm** | **2.28 mm** | **3.20 mm** | **11/16** |
| Same learned side correction given the opposite side | 16.32 mm | 8.35 mm | 9.48 mm | 8/16 |
| Symmetric command-based motion forecast | 7.66 mm | 4.22 mm | 5.43 mm | 9/16 |
| Side-aware command-based motion forecast | 2.37 mm | 2.15 mm | 2.91 mm | 11/16 |
| Direct binary / direct clearance chooser | — | — | — | 11/16 each |
| Always tight / always wide | — | — | — | 10/16 / 7/16 |
| Same scorer with the true early pose, in hindsight | — | 0 mm | 0 mm | 11/16 |

Four starts were tight-only and one was wide-only. The symmetric forecast found two of the four tight winners and missed the wide winner. The side-aware forecast found all four tight winners and the wide winner. Against always-tight the gain was one completion. All 32 physical executions enter the result. The test consists of eight new mirror pairs around one decision boundary in the same simulator.

## Contact prediction and the exception

The angle-dependent pattern repeated. On all four negative-angle pairs the wide push moved farther toward the bypass side on the right (mean right-minus-left +13.46 mm). The positive-angle pairs showed a small difference in the opposite direction (mean −1.24 mm). Mean mirror error fell from 13.65 to 4.07 mm at negative angles and from 1.37 to 0.10 mm at positive angles. Across both routes, the separate first-contact timing error fell from 0.90 to 0.20 command steps, and the error in sideways travel by step 18 fell from 2.62 to 0.59 mm. These contact predictions are diagnostics. The decision model directly predicts a step-32 pose from pre-action inputs.

The side-aware forecast improved the mirrored difference on seven of eight pairs. On 4904/4905 it predicted a 17.17 mm difference and the simulator measured only 4.49 mm. It overestimated the separation because it predicted 64.93 mm sideways for the left wide push; reality reached 75.99 mm. On the right start its estimate became more accurate and crossed the lane boundary in the correct direction, rescuing 4904. This example shows how the error on a pair can worsen while the forecast improves the choice for one member of that pair.

![Wide-push displacement forecasts and realised choices across the fresh mirror pairs](mirror-decisions.png)

## Why the loop stopped

The prospective stopping condition was met. Error in an action-relevant physical difference fell by 72%, and five changed rankings produced three more actual completions with no losses. The direct clearance chooser and the command-only side-aware motion predictor matched every choice. A larger run of the same local comparison cannot distinguish methods on starts where their rankings agree. The open question is whether predictive supervision helps under a change that separates those rankings. A candidate next comparison is to vary the finish-lane requirement on saved trajectories, freeze the goal-conditioned scoring rules before grading, and give a direct geometry/clearance baseline the same goal and training information. That would be a new decision-utility test on existing physical trajectories.

## Experimental record

The earlier 39 mm test found two mirrored starts that required opposite pushes. The corrected Cosmos forecast made almost the same physical prediction on both sides. The first finger contact and the subsequent block motion differed. This experiment tests whether adding that missing difference to the forecast helps the same scorer choose before the robot moves. [Previous mirrored reversal](../near39_push_2026-11-25/README.md) · [Prospective protocol and stopping conditions](protocol.md)

## The saved-data experiment

The 16 earlier starts at 39 mm now supply development data. On the wide push, first finger contact came earlier on the right in all eight mirror pairs. At negative angles the right-hand push carried the block farther toward the edge in all four pairs. At positive angles the wide endpoints were much closer after reflection. Withholding both sides of each geometry at once gave a mean error of 9.21 mm in the mirrored endpoint difference for a fitted symmetric predictor and 1.88 mm for its side-aware counterpart. The original corrected Cosmos baseline gave 9.25 mm. These checks reuse the setup that suggested the hypothesis. [Held-out development pairs](development-folds.json)

## What changes in the forecast

Both new pose models start with the same previously corrected Cosmos samples. Each predicts an additional correction to block position and heading for each route. Both train on the same 16 starting states and the same measured step-32 targets. The symmetric model uses the initial camera-estimated block angle and post separation. The side-aware model also receives bypass direction from the proposed commands and its interactions with angle and separation. Both use the same ridge penalty and the same geometric scorer. The input side is known before action. [Model fit and inputs](model.py) · [Frozen coefficients](weights.json)

We also fit both pose corrections with the existing command-based pose estimator as their starting point. Two direct controls receive the same side-aware starting features and predict either the final success difference or the final clearance-margin difference between routes. Separate regressions estimate first-touch step and lateral displacement by step 18. They check whether early contact behaviour is predictable. Route selection itself uses the forecast step-32 pose. A supplementary negative control reverses only the side value supplied to the fitted side terms, retaining the physical coordinates, proposed commands, actual generated samples and scorer.

## Fresh test

Each of eight new geometries draws a block angle, post separation and lane offset before mirroring that geometry left and right. Both commands at each start share the same 64-step continuation. All 16 starts and the original native success rule enter the outcome comparison. The eight pairs share a simulator, gripper, task and camera setup.

All 96 generated poses were readable. The [execution receipt](../../outputs/side_contact_push_2026-11-25/rollout-receipt.json) predates the physical trials. Both batches completed. Four cross-device replays had byte-identical commands and result records, and their per-substep clearance arrays were exactly equal. These controls add no independent decisions. The audit reproduced every native success from recorded contact and final geometry, matched all 32 proposed command prefixes to the executed prefixes, and verified every shared 64-command continuation. [Scoring and verification](study.py) · [Device replay check](crosscheck.py)
