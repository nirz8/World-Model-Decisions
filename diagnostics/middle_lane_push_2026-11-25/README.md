# Does a better motion forecast help where the two plans are close?

**On eight fresh middle-lane starts, the corrected forecast rescued three choices over the simple command forecast and lost none. Always pushing wide also achieved every available success.**

On the earlier centre and edge starts, correcting the forecast rescued four choices over raw Cosmos, but a simple command forecast made the same sixteen choices. The present experiment moves the block into the unsampled region between centre and edge, where the models could recommend different pushes. [Prior finding and development-only boundary check](../paired_push_prediction_2026-11-25/README.md) · [Prospective protocol](protocol.md)

We fixed eight fresh starts at 28–31 mm toward the bypass-side edge and balanced the bypass side and initial block-angle sign. The two plans push tightly or widely around the same post. Each receives the same 64 follow-up commands. The plan completes only if the block stays on the counter, avoids the post, clears the finish line and ends within the lane. All scoring uses the same rule. Learned coefficients come from eight earlier starts. Each Cosmos prediction uses the same starting views, proposed commands and three matched seeds per route. The DGX verified the [sealed choices](../../outputs/middle_lane_push_2026-11-25/sealed-choices.json) at 11:41:01 UTC, before starting either route. All 48 forecasts were readable. The command forecast chose tight eight times. Both learned motion forecasts chose wide on the same five starts. [Execution receipt](../../outputs/middle_lane_push_2026-11-25/rollout-receipt.json)

## What happened when the forecasts disagreed?

**The corrected forecast raised completions from 4/8 to 7/8 over commanded motion.** It switched from tight to wide on five starts. Three switches avoided a post collision, one exchanged two successful pushes and one exchanged two failures. Every available success could also be obtained by always pushing wide. Four starts had two successes, three had a wide-only success and one had two failures.

| Starting state | Command forecast | Corrected Cosmos | What actually happened |
| --- | --- | --- | --- |
| 4700 | Tight | Tight | Both succeeded |
| 4701 | Tight | Wide | Both hit the post, at steps 37 and 39 |
| 4702 | Tight | Wide | Tight hit the post at step 42. Wide finished |
| 4703 | Tight | Wide | Both succeeded |
| 4704 | Tight | Tight | Both succeeded |
| 4705 | Tight | Wide | Tight hit the post at step 40. Wide finished |
| 4706 | Tight | Wide | Tight hit the post at step 39. Wide finished |
| 4707 | Tight | Tight | Both succeeded |

The paired gain over commanded motion was 37.5 percentage points, with three fixes and zero breaks. The prespecified stratified bootstrap interval was +25 to +50 points. It is conditional on only two starts in each of four design cells. Only three choices changed success. A two-sided exact sign test on those three gives p = 0.25. These counts describe the selected middle-lane region.

## Which part of accuracy helped?

| Forecast or rule | Mean endpoint error | Error in the difference between pushes | Completions |
| --- | ---: | ---: | ---: |
| Raw Cosmos | 52.1 mm | 9.65 mm | 4/8 |
| Correct the shared block pose only | 6.9 mm | 9.65 mm | 4/8 |
| Correct the difference between pushes only | 52.0 mm | 6.44 mm | 7/8 |
| Correct both | 6.1 mm | 6.46 mm | 7/8 |
| Commanded motion | 19.1 mm | 6.56 mm | 4/8 |
| Fitted motion from the starting view and commands | 5.4 mm | 6.30 mm | 7/8 |
| Direct chooser from the starting view and commands | — | — | 7/8 |
| Always tight / always wide | — | — | 4/8 / 7/8 |
| True step-32 block pose with the same scorer | 0 mm | 0 mm | 7/8 |
| Best attainable count | — | — | 7/8 |

Correcting the location error shared by both pushes removed about 45 mm of mean endpoint error and rescued zero choices relative to raw Cosmos. Correcting how the two pushes differed rescued three while leaving mean endpoint error at 52 mm. That correction alone chose wide on every start. It captured a useful route preference in this region. These eight starts give no instance where that preference needed to reverse to succeed. The forecast using both corrections chose the same route as the fitted motion model and the scorer supplied with the true early pose on every start. The direct chooser differed once, when both routes succeeded.

Adding generated views to the fitted predictor yielded the same choices on all eight middle-lane starts and, separately, all sixteen earlier centre/edge starts. The raw-image signal's incremental decision value is still open. The errors in the table average the two physical landmark distances or their paired displacement errors over matched forecast seeds and starts. All eight starts count toward every metric. [Per-start measurements and paired comparisons](results.json)

![Predicted block positions and actual paths for the eight starts](tracks.png)

The diamond marks the block centre when the simulator first registered block–post contact. The block is 60 × 36 mm, so a corner can touch while its centre is clear of the post.

## Where the next test has room to teach us something

The next comparison should require both routes to win under similar starting offsets. Two archived development starts point to a specific region. At 4505, the block began 38.6 mm from centre and only wide succeeded because tight hit the post. At 4507, it began 39.9 mm from centre and only tight succeeded because wide finished 0.04 mm outside the lane. Both start views put the block about 38 mm from centre. Their observed angles and post separations differed. The small lane miss at 4507 makes independent repetitions with continuous margins especially important. These two cases helped fit the current predictor and serve only to design a fresh test. [Original paired push outcomes](../same_side_push_2026-11-24/README.md)

A small next test could hold the offset near 39 mm, cross starting angle with post separation, and measure both final lane margins and collisions for both routes. Lock all choices before execution, including a direct chooser from initial geometry. First ask whether both directions of choice are physically consequential. Then count fixes and breaks against always-wide, the simple command forecast and the fitted model using only the starting view and commands. That would test whether a better prediction can identify which risk matters from one start to the next.

The audit matched all eight starting physics states and observations to both executions, all sixteen 32-command prefixes to their sealed proposals, and both 64-command continuations within every pair. It checked 1,536 executed commands and recomputed native success using the recorded contacts and final geometry. Both forecast workers and the simulator returned success. [Sealing and evaluation code](study.py) · [Simulator run log](../../outputs/middle_lane_push_2026-11-25/rollout.log)
