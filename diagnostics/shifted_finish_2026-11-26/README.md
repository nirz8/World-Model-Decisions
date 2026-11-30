# A more accurate early forecast can choose the worse push

On the same 16 saved starts, changing the finish target reversed the value of a previously successful forecast improvement. With the original centred lane, adding side-specific contact prediction rescued three choices. With the two shifted targets, it **broke two choices and fixed none**, even though its average error in early sideways position fell from **3.41 to 1.34 mm**. A correction trained to predict where the block would finish rescued three choices and broke none, reaching **all 16 attainable completions out of 32 goal decisions**.

## A decision that really depends on the goal

We looked for two equal-width targets on the 16 development starts only. Four of 234 candidate pairs met both requirements. The same start sometimes needed opposite pushes, and choosing a fixed push for each goal still missed available successes. The selected centres were **60 and 70 mm toward the bypass side**, each with a 5 mm allowance. Four development starts needed tight for one and wide for the other. The targets and all before-action methods were locked before regrading the separate evaluation trajectories. The physical paths had already been studied under the original goal. [Selection protocol](protocol.md) · [Development screen and fitted controls](development.json)

On evaluation, **five of 16 starts** needed opposite pushes for the two targets. Those five spanned four mirrored geometries and retained their opposite winners when either target's half-width varied by 1 mm. On the inner target, eight starts required tight and eight had no winning push. On the outer target, six required wide, one required tight, one allowed both, and eight allowed neither. A chooser allowed to know the outcomes but forced to keep one push per start across both goals could reach at most **11/32**. Choosing tight for the inner target and wide for the outer target, using only the goal, reached **15/32**. Only **one** further completion was available beyond that rule.

## What the choosers did

Each row counts successful choices on the same 32 start–goal decisions. Both pushes were actually executed once per start and their recorded outcomes were graded for each goal. Each goal has eight attainable successes. The last column counts the five starts on which the method chose correctly for **both** goals when the winner reversed.

| Method | Inner | Outer | Total / 32 | Both choices right on reversals / 5 |
| --- | ---: | ---: | ---: | ---: |
| Keep the original centred-lane choices | 8 | 3 | 11 | 0 |
| Tight for inner, wide for outer | 8 | 7 | 15 | 5 |
| Direct starting-state clearance chooser | 8 | 7 | 15 | 5 |
| Direct margin trained for each goal | 8 | 7 | 15 | 5 |
| Raw Cosmos, early position | 4 | 5 | 9 | 0 |
| Symmetric forecast, early position | 8 | 7 | 15 | 5 |
| Side-aware forecast, early position | 8 | 5 | **13** | 3 |
| Symmetric forecast, projected finish | 8 | 8 | **16** | 5 |
| Side-aware forecast, projected finish | 8 | 8 | **16** | 5 |
| Command-based forecast, projected finish | 8 | 8 | **16** | 5 |
| Best attainable across both pushes | 8 | 8 | **16** | 5 |

The early scorer used the step-32 landmark estimate for the lane and projected the common continuation forward for the finish line and post. Giving it a more accurate early sideways position changed nine choices. Seven changes had equal outcomes. On the outer targets at 4910 and 4914 it switched away from the successful wide push. The symmetric forecast chose tight for every inner target and wide for every outer target, exactly matching the simple goal rule. The more accurate early forecast found 13 completions, two fewer than either direct clearance method.

We also sealed a terminal-position correction before grading. Using only the development trajectories, it learned the difference between the early landmark estimate and the final block centre for each push from the initial pose and bypass side. It changes only the lateral position the goal scorer uses. The side-aware estimate's final sideways error fell from 5.66 to 2.30 mm. Five choices changed, fixing the outer choices at 4910, 4914 and 4915 and breaking none. All three fixes came from two mirrored geometries. The corrected symmetric forecast also reached 16. The corrected command-based forecast made exactly the same 32 choices as the corrected side-aware Cosmos forecast. These comparisons show that estimating the finish improved choices in this bank. They leave the added decision value of generated images open.

## Where the early score went wrong

**At 4915, even the exact physical centre at step 32 pointed to the losing push.** The outer target accepted a final centre between 65 and 75 mm. Wide was inside at step 32 (72.37 mm). Tight was outside (63.37 mm). During the identical remaining 64 commands, wide drifted to **76.62 mm** and failed, while tight drifted to **66.84 mm** and succeeded. Both cleared the post. The projected-finish forecast selected tight. Its estimates were 64.75 and 76.15 mm, so it selected the smaller predicted miss. It got the ranking right despite expecting both routes to miss. The direct chooser estimated 63.83 and 74.86 mm and selected wide. This single start accounts for the entire one-completion advantage over the direct chooser.

![Recorded block centres from step 32 through the finish at start 4915](after-step-32.png)

**The early position itself also has two meanings in these records.** The scorer reconstructs the centre in two dimensions from two markers on the front of the block. The native success check uses the simulator's physical block centre. Even with exact marker coordinates, those positions differed sideways by 0.68 mm on average across the 32 pushes. Actual motion from the physical centre at step 32 to the finish averaged 5.50 mm in absolute value. At 4910 the reconstructed early centres favored tight for the outer target, while the physical centres already favored wide.

With the same early post and finish-line checks, the exact early markers selected 14/32, the exact physical centre at step 32 selected 15/32, and the actual final sideways position selected 16/32. Replacing only the post and finish-line clearance with their measured final values left the exact-marker result at 14. A post-grade check split the learned correction into two terms trained on development data. Correcting only the marker offset gave the side-aware forecast 15. Predicting only the subsequent physical motion gave 15, missing a different start. Together they gave 16 and exactly reproduced the original sealed correction. This distinguishes the two effects and identifies 4915 as the clearest case for a horizon test. [Centre and motion check](centre-check.json)

## Strength of the evidence and stopping point

The paired gain for the better early forecast versus the simpler early forecast was **−2/32** (zero fixes, two breaks). The descriptive paired 95% bootstrap interval was **−15.6 to 0 percentage points**. Projecting the side-aware forecast to the finish gave **+3/32** versus its own early score (three fixes, zero breaks, **0 to +21.9 points**) and **+1/32** versus the direct chooser (one fix, zero breaks, **0 to +9.4 points**). Each resampled unit contained both mirrored starts and both goals. These intervals describe eight geometries. The original contact study and this goal comparison share the same evaluation trajectories.

We stopped because the recorded mechanism changes what would be worth testing next. A more accurate short forecast can make the robot worse at selecting a plan if the ranking changes during the common follow-up actions. Even exact early physical positions missed one available completion here. The next independent comparison should freeze the goals, both forecast horizons and the direct baseline, then test on fresh starts containing enough cases where later motion can reverse the early ranking. Count how often this occurs and whether anticipating it beats the direct chooser. The one-start advantage over the direct chooser is the part most in need of replication.

## Reproducibility

All 96 goal-independent Cosmos samples were readable. The signed target was supplied numerically to the scorers. The saved camera views show the original painted lane. We evaluated a changed finish criterion for fixed actions. Each start shared initial physics and images and had exactly the same 64 follow-up commands for tight and wide. The audit verified all 64 route–goal grades against the native traces, reproduced the archived centred forecast scores, and checked all attainable successes using the measured final geometry. No new simulator or Cosmos runs were needed.

[Sealed before-action predictions](choices.json) · [Every grade, method and paired comparison](results.json) · [Goal qualification](development.py) · [Scoring and verification](study.py) · [Post-grade centre audit](check_centres.py) · [Original side-aware comparison](../side_contact_push_2026-11-25/README.md) · [Centred width comparison](../lane_goal_transfer_2026-11-26/README.md)
