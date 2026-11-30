# Which camera drives the missed-grasp preference in case 210?

The recorded wrist view flipped the mean preference from grasp 195 (pickup) to grasp 197 (miss). Restoring the predicted wrist view restored the preference for 195, even with both side cameras recorded. This finding concerns the conditional value scorer at the step-128 endpoint of one saved decision.

All three candidates started from the same observation and executed 32 commands. Plan 195 picked up the mug in all three saved continuations and finished once. Plans 196 and 197 missed the pickup and finished zero times. Each plan kept its original action and its own recorded robot state in every comparison. We changed the image pixels for one or more cameras and passed all three views through the same encoder. The three scoring seeds were 405–407.

## Recorded versus predicted views

Each row names the views replaced by that plan’s recorded images. The remaining views came from its saved prediction. The gap is the score of 197 minus the score of 195, in thousandths of one model-score unit. Positive values favor 197. The winner column includes all three candidates.

| Recorded views | Mean-score winner | Winners by scoring seed | Gap × 1,000 |
| --- | ---: | ---: | ---: |
| None | 195 | 195, 195, 195 | -1.051 |
| Wrist | 197 | 197, 197, 197 | +3.396 |
| Left | 195 | 195, 195, 195 | -1.321 |
| Right | 195 | 195, 195, 195 | -1.118 |
| Left + Right | 195 | 195, 195, 195 | -1.164 |
| Wrist + Left | 197 | 197, 197, 197 | +3.271 |
| Wrist + Right | 197 | 197, 197, 197 | +3.381 |
| Wrist + Left + Right | 197 | 197, 197, 197 | +3.045 |

## Exchanging the two grasps’ recorded views

Here all camera images and robot states come from the recorded endpoints. Each named image moves from plan 197 to 195 and vice versa. All other inputs stay with their original plan. The third plan (196) retains its measured full-recording score. Exchanging the wrist tests whether the particular missed-grasp image carries the score advantage, even when both options already have real images.

| Recorded views exchanged | Mean-score winner | Winners by scoring seed | Gap × 1,000 |
| --- | ---: | ---: | ---: |
| Wrist + Left + Right | 197 | 197, 197, 197 | +3.045 |
| Wrist | 195 | 195, 195, 195 | -6.179 |
| Left | 197 | 197, 197, 197 | +2.962 |
| Right | 197 | 197, 197, 197 | +2.996 |
| Wrist + Left + Right | 195 | 195, 195, 195 | -6.324 |

![The wrist, left, and right images at step 128 for grasps 195 and 197.](recorded-views.png)

Every wrist-only exchange reversed the three-way winner to 195. Exchanging the left or right image alone kept 197 first in every repeat.

The wrist images differ in the framing of the mug and in the handle’s position relative to the fingers. The intervention changes the whole wrist image. It leaves open which feature the scorer responds to and whether the same effect occurs at other starts. Views combined across sources can also describe an inconsistent scene.

The independent audit rebuilt the complete encoder video for every tested combination and verified its digest against the exact video seen by the encoder. All 96 value calls preserved the fixed action, robot state and current observation. All 24 control calls reproduced the complete archived value outputs exactly. Both bounded model jobs finished. The test used saved evidence throughout, and new task collection is paused. [Pre-run protocol](protocol.md) · [Scores, seed-level choices and effects](results.json)

The local audit initially stopped while rebuilding the archived output for a checksum because the saved value frame has one fewer array dimension. Restoring its single time dimension let the full-output comparison run. All checks then passed on the original traces.
