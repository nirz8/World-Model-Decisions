# Predicting the finish rescued seven choices on fresh starts

The frozen finish projection improved the side-aware forecast from **32 to 39 successful choices out of 64**. It changed 18 choices, fixed nine and broke two. The mean error in the predicted final sideways position fell from **4.65 to 1.91 mm**. Both routes were executed at all 32 new starts, so we know the best attainable result was **41/64**.

Two new starts reproduced the physical reversal seen previously at 4915. Wide was inside the outer target and tight was outside at step 32. By step 96, tight alone succeeded. The finish projection and the direct clearance chooser both anticipated these reversals. Their five disagreements elsewhere had equal outcomes, and both missed the same two available successes. The earlier one-completion advantage over the direct chooser did not recur.

![Fresh completions by sampling group and the recorded trajectories at start 5017](fresh-choices.png)

## Results by sampling group

The first 16 starts repeated the earlier distribution. The other 16 deliberately sampled positive block angles and high initial offsets, where the earlier experiment had found its three rescues. Each group contains eight independently drawn mirrored geometries and 32 start–goal decisions. The two target bands were 55–65 and 65–75 mm toward the bypass side. Fourteen of the 32 starts required opposite pushes for the two goals.

| Before-action chooser or reference | Original mix / 32 | Positive-angle, high-offset mix / 32 | Total / 64 |
| --- | ---: | ---: | ---: |
| Raw Cosmos, early position | 8 | 14 | 22 |
| Symmetric forecast, early position | 16 | 21 | 37 |
| Side-aware forecast, early position | 15 | 17 | **32** |
| Same side-aware forecast, projected finish | **16** | **23** | **39** |
| Symmetric forecast, projected finish | 16 | 23 | 39 |
| Command-based forecast, projected finish | 16 | 23 | 39 |
| Direct chooser predicting final clearance components | 16 | 23 | **39** |
| Direct margin trained for each goal | 15 | 23 | 38 |
| Tight for inner target, wide for outer | 17 | 22 | 39 |
| Best attainable over both pushes | **17** | **24** | **41** |

The gain over the same side-aware early forecast was **+1** in the original mix (two fixes, one break) and **+6** in the targeted mix (seven fixes, one break). The pooled gain was **10.9 percentage points**, with a descriptive paired 95% bootstrap interval of **+1.6 to +20.3 points**. The resampling unit was the mirrored geometry, retaining both starts and both goals and sampling within each group. The corresponding group intervals were −6.3 to +12.5 and +3.1 to +34.4 points. The pooled result describes this deliberately mixed cohort.

The earlier finding about accuracy at the wrong time also recurred. Side-specific correction reduced early sideways error against the recorded landmarks from 2.59 to 1.08 mm, yet the early chooser lost five completions versus the simpler symmetric forecast and gained none. Adding the same finish correction to either forecast yielded 39. The command-based finish forecast also reached 39, with three different choices that had equal outcomes.

## Two observed reversals and two shared misses

Both reversals occurred on separate mirrored geometries in the targeted group. All four pushes cleared the post. The following measurements are the actual physical block centres. The outer target required a finish strictly between 65 and 75 mm.

| Start | Tight at step 32 → finish | Wide at step 32 → finish | Early choice | Finish projection | Direct clearance |
| --- | ---: | ---: | --- | --- | --- |
| 5017 | 63.71 → **66.58 mm** | 73.02 → 77.02 mm | Wide, failed | Tight, succeeded | Tight, succeeded |
| 5025 | 64.11 → **67.57 mm** | 73.34 → 75.49 mm | Wide, failed | Tight, succeeded | Tight, succeeded |

These were the only two decisions where substituting the observed final centre for the observed step-32 physical centre fixed the common scorer's choice. Both also satisfied the stricter test in which exactly one push is inside the target at step 32 and the other alone is inside at the finish. The 5025 wide push missed by 0.49 mm. Across the other 62 decisions, finish projection still improved on early scoring, from 32 to 37 successes. The total gain of seven therefore includes **two genuine physical reversals** and **a net five other corrections**. With exact early landmark positions the scorer reached 35, with exact early physical centres it reached 39, and with exact final sideways positions it reached 41. These three hindsight controls retain the same post and finish-line scoring.

Compared with the fixed action per goal, projection rescued 5017 and 5025 and lost 5003 and 5019, a net tie at 39. The two learned choosers also made the same two consequential mistakes.

- **5003, outer target.** Both learned methods picked tight. Tight cleared the post but finished at 63.75 mm. Wide finished at 71.15 mm and succeeded. The finish projection estimated 66.55 mm for tight.
- **5019, outer target.** Both picked tight again. Tight struck the post at command 38 and finished at 51.82 mm. Wide cleared the post and finished at 74.58 mm. The finish projection estimated 67.54 mm for tight and 76.20 mm for wide. The direct model estimated 67.10 and 75.72 mm. Both methods overestimated where tight would land.

Across all choices the direct component model had 1.86 mm mean final lateral error, compared with 1.91 mm for the projected Cosmos forecast. Their five differences in route choice produced zero fixes and zero breaks relative to each other. The best hindsight chooser restricted to one action for both goals at each start could reach 27/64. The best chooser restricted to one action per goal across starts could reach 39/64.

## What this resolves

Forecasting the final position instead of treating the early position as the finish improved decisions on fresh starts. Actual motion during the common follow-up can reverse which action will succeed. Both cases occurred in the region deliberately sampled for them. The direct method anticipated both and reached the same success count as forecast-based selection. The added decision value of generated images remains open.

For the next experiment, 5003 and 5019 provide examples of the prediction both approaches still get wrong. A useful next comparison would vary an observable condition that affects contact or later motion, give both methods the same observation history, and keep the finish target and direct baseline fixed. Check on development starts that this produces consequential disagreements before allocating another independent cohort.

## Experimental record

All methods and target weights were frozen from the preceding study. The same 32 early action commands were provided to Cosmos, with three fixed-seed samples per route. The longer forecast adds a previously fitted sideways displacement to the same early forecast. The new task supplied numerical finish goals to the scorers and used the original camera scene. This is a test of two scoring horizons on prescribed simulated actions. All 192 generated samples were readable. The DGX verified the decision seal on 26 November at 11:57:09 UTC before launching either physical batch. Both batches finished. Each new route was executed once in the simulator.

The audit checked that all 32 starts were distinct from the 32 prior development and evaluation starts, that each tight/wide pair had a common initial state and identical final 64 commands, and that all 128 route–goal grades followed from the raw 96-step traces. A separate calculation reconstructed the swept post and finish geometry and reproduced both reversal definitions, the 14 sealed methods' completion counts and the primary fixes and breaks.

[Frozen protocol](protocol.md) · [All decisions sealed before execution](../../outputs/horizon_replication_2026-11-26/sealed-choices.json) · [DGX receipt](../../outputs/horizon_replication_2026-11-26/rollout-receipt.json) · [Full paired results](results.json) · [Scoring](replicate.py) · [Independent audit](audit.py) · [Earlier saved-start study](../shifted_finish_2026-11-26/README.md)
