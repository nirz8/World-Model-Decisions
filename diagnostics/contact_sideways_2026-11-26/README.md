# Does a correct sideways contact measurement rescue a push choice?

**Yes for some mistakes introduced by the camera estimate. Neither chooser used the actual motion to fix a mistake that it already made before observing contact.** The direct chooser recovered two successful pushes and the forecast chooser recovered one when calibrated to the actual measurement. Both still missed the one additional success available to their start-only versions.

## Why the camera estimate was off

The tracker finds two painted dots near the front of the block. It assumes both dots are 21.5 mm above the table when it turns pixels into positions. During contact the block tips. From an angled camera, a dot moving up or down also appears to move sideways. The tracker then uses the direction between the two dots to locate the centre of the block, 30.4 mm behind them.

We tested each part using the same saved exposures, camera calibration and visible dots. Errors below are mean absolute differences from the recorded sideways movement of the block centre over steps 12–16, across all 32 evaluation starts.

| What the tracker receives | Mean error | Correlation with actual sideways motion |
| --- | ---: | ---: |
| Detected pixels and the usual fixed height | 2.84 mm | −0.20 |
| Perfect dot pixels and the usual fixed height | 2.78 mm | −0.41 |
| Same detected pixels with each dot's recorded height | 0.76 mm | +0.85 |
| Exact horizontal dot positions, using the same rule to infer the centre | 0.21 mm | +1.00 |

At 5019 the camera reported 8.61 mm sideways. The block actually moved 5.14 mm. Accounting for the two dot heights, which changed from roughly 21.3/21.3 mm to 21.1/22.6 mm, gave 5.25 mm from the same pixels. The height correction helped on both bypass sides. The shorter steps 14–16 remained harder to read. Correct heights reduced mean error from 2.18 to 0.92 mm, but the correlation was still close to zero. The recorded heights are simulator information.

![Sideways motion from the same images plotted against recorded motion, with fixed and recorded dot heights](sideways-estimates.png)

## What the two choosers did

Both received the same two sideways differences from the simulator (steps 12–16 and 14–16) before the tight or wide push diverged. Forward motion and heading still came from the camera. We retained the original forecasts, scorer, plans and goals. The matched comparison recalibrates each chooser on the 16 development starts using the same type of measurement it will receive at evaluation. The 32 evaluation starts yield 64 start–goal decisions. At 24 decisions just one push succeeded, at 10 both succeeded and at 30 neither succeeded. That makes 34 completions attainable. [Comparison protocol](protocol.md)

| Continued from the observed contact | Choose from the start | With camera motion | With actual motion, matched calibration | Fixes / losses vs camera | Fixes / losses vs start |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct chooser | 33/64 | 29/64 | 31/64 | 2 / 0 | 0 / 2 |
| Forecast chooser | 33/64 | 31/64 | 32/64 | 1 / 0 | 0 / 1 |

The direct chooser recovered the outer goal at **5010 and 5016**. The forecast chooser recovered it at **5017**. Each also changed one choice where both plans had the same outcome. The paired 95% intervals for the gains over camera motion were 0 to 7.8 and 0 to 4.7 percentage points, respectively, resampling mirror pairs within each sampling group. Holding the forecast images at their start-of-push version throughout gave 28/64 with camera motion and 31/64 with actual motion, recovering three losses. [Per-decision scores and paired comparisons](choice-results.json)

We also tried literally swapping in the actual numbers at evaluation while keeping the input scaling and weights learned from the camera measurements. The direct chooser fixed two camera mistakes and introduced two (29/64). The forecast chooser fixed two and introduced five (28/64). A more accurate input changed the choices, but the old relationship learned from the biased input transferred poorly.

## Where a correct contact observation still fell short

- **5013, outer goal.** This was the only reachable success missed by both start-only methods on the continuous runs. The camera measured 6.64 mm of contact motion and the block actually moved 7.98 mm. With the actual value, both choosers still selected tight. Tight finished at 64.36 mm, 0.64 mm outside the 65–75 mm lane. Wide finished inside at 68.00 mm. Even with matched calibration, the forecast scored tight at +4.58 mm and wide at −2.72 mm. This leaves a concrete question about how the model maps early motion to the two final positions.
- **5003 and 5019, outer goal.** In the continuous runs, both tight and wide succeeded at both starts after the shared 16-command approach. In the separate comparison using the exact original routes after a simulator reset, only wide succeeded. Adding actual contact motion to the original historical choosers left both choosing tight at both starts. The later recalibrated direct chooser did recover 5003 compared with its camera-contact version, but its start-only version had already chosen wide. Its choice at 5019 was already successful. The recalibrated forecast chose wide at both throughout.

For the project question, this isolates one way a forecast pipeline can lose useful information. A biased contact measurement introduced avoidable mistakes, and correcting it recovered some of them. These saved cases give no evidence that either chooser can gain an additional completion over its starting information by seeing the exact early sideways displacement. The remaining question at 5013 concerns the forecast of the *difference between the two pushes at the finish*. The saved per-route scores and trajectories can distinguish an error in that difference from a scorer that ranks accurate finishes incorrectly. Collection remains paused.

## Verification

The comparison reused only saved files. The camera reconstruction checked the block centre and both landmarks against logged positions at 144 frames (48 starts × 3 times) and reproduced the original contact measurements. The choice replay reproduced the earlier camera-input weights, scores and selections, and verified source and input hashes. A separate read of the archived trajectories checked all 256 route–goal outcomes across the continuous and reset comparisons, all 2,688 choices against the saved scores, and each reported fix and loss. Evaluation outcomes were already known from the previous study, so this is a retrospective diagnostic. [Camera measurements and geometry checks](camera-results.json) · [Original contact study](../contact_observation_2026-11-26/README.md)
