# Can a better release forecast pick the better action?

A forecast using the hand's recent movement reduced the average error in how the three release plans differed by **25%**, from 32.0 to 24.1 mm. It still chose inward at **all 16 starts**, even though the choices were scored separately and none of the scores tied for first. That gives **10/16 completed tasks**, exactly what always choosing inward achieves. A hindsight correction with almost the same average error (24.0 mm) changed the choice that mattered and reached **11/16**, the most these saved plans could complete.

The difference comes from start 226. The new forecast predicted that moving inward would leave the mug **0.2 mm closer** to the target horizontally than lowering it. The recorded inward motion left the mug **112.5 mm farther** away. At 228 the effect went the other way. Inward was 15.2 mm closer than lowering, and only inward finished. Both plans opened the gripper at the same time at both starts. A model that predicts less movement everywhere can reduce average error while still getting the *direction* of an important action effect wrong.

![Recorded side-camera crops at the end of the 32-command release, showing opposite preferred motions at starts 226 and 228.](release-comparison.png)

Distances in the figure are horizontal distances from the target after 32 commands. “Finished” means the saved trajectory eventually met the full task rule, including hand withdrawal. The image crop and camera are the same in all four panels. Traces supplied the labels.

## What information was available when choosing?

Every plan starts from the same physical state within its comparison. The alternatives are to stay here, lower by 15 mm or move inward by 30 mm. Those distances describe the requested adjustment. All plans keep the gripper closed for 16 commands, then request opening for 16 commands. Each plan has the same follow-up controller within its cohort. The primary analysis covers the two comparable eight-start blocks at 222–229 and 230–237. The replication starts are distinct, although their outcomes were already known when we designed this analysis.

The original position forecast assumes the mug moves by the requested amount. The new forecast scales that movement using the response of the hand to commands in the **16 steps before** release. The scoring rule, which rewards ending close to the target, is identical. Both forecasts use the simulator's current mug and target positions. The new estimate also uses the previously observed robot hand positions and issued commands. It was specified after the hindsight comparisons below, then run once with no fitted parameters. Its simplifying assumption is that recent hand response predicts how far the next adjustment will carry the mug. It does not model tipping or sliding after opening. [Methods and order of checks](protocol.md)

| Evidence used by the same scorer | Mean endpoint error | Mean error in the difference between plans | Development completions | Replication completions |
| --- | ---: | ---: | ---: | ---: |
| Current position + requested move | 39.1 mm | 32.0 mm | 4/8 | 6/8 |
| Current position + move estimated from recent hand response | 39.2 mm | 24.1 mm | 4/8 | 6/8 |
| Current position only, same prediction for all plans, ties go inward | 39.5 mm | 24.5 mm | 4/8 | 6/8 |
| Correct only the position error shared by the three plans | 18.9 mm | 32.0 mm | 4/8 | 6/8 |
| Correct only the plan-specific errors | 36.4 mm | 0.0 mm | 5/8 | 6/8 |
| Correct a quarter of each forecast's full error | 29.3 mm | 24.0 mm | 5/8 | 6/8 |
| Supply actual future mug positions | 0.0 mm | 0.0 mm | 5/8 | 6/8 |
| Best possible choice from the saved outcomes | — | — | 5/8 | 6/8 |

Endpoint error is the Euclidean distance to the observed mug position at +32. The second error compares the predicted and measured **3D displacement between each pair of plans**. We average the three pairs within each start, then give starts equal weight. The new forecast improved that measure at 12/16 starts and changed the selected plan once, at 225, where both choices succeeded. Absolute endpoint error stayed roughly level. Even predicting no movement at all gives a similar average pairwise error because many of the actual movements are small.

The last four position substitutions use future information. For the shared correction, translate all three forecasts by their average error vector. For the plan-specific correction, repair the differences among the three positions while leaving their common offset in place. Both interventions keep the same actions and scorer. Only 226 adds a completion. Shared correction keeps inward first there. Plan-specific correction chooses to release here, which succeeds. Correcting one quarter of the full error chooses lower, which also succeeds. The 50% and 75% checks retain the same completion counts. The original and fully corrected scores and choices reproduce the earlier archived comparisons. [All scores, errors and per-start choices](results.json)

## Does early support identify which plans finish?

We transferred the previous physical support rule without altering its thresholds. A mug passes when it is in the placement region, touching the machine, clear of the counter and two-finger grasp, and steady within 2 mm over eight samples. The rule was measured directly from simulator traces. A visual model would have to infer it. At step 384 every candidate is still at the shared decision state, and the flag is false throughout both primary blocks. At +32 it is informative.

| Saved cohort | Decisions | Always inward | Actual support at +32, ties favor inward | Best available |
| --- | ---: | ---: | ---: | ---: |
| Corrected development, 222–229 | 8 | 4 | 5 | 5 |
| Independent replication, 230–237 | 8 | 6 | 6 | 6 |
| Earlier copied reach, 222–229 | 8 | 3 | 3 | 3 |
| Earlier feedback withdrawal, 218–221, two grasps per start | 8 | 6 | 6 | 6 |
| Earlier fixed-command withdrawal, same eight release states | 8 | 0 | 0 | 0 |

In the primary 48 trajectories, 19 passed the +32 support test, and all 19 finished. Two more finished after failing that early test. Comparing only pairs with different eventual outcomes, the flag ranked the successful plan strictly higher in **11/14** pairs and tied the remaining three. Those pairs are clustered within starts. At 226 the rule picked lower outright. At 237 it gave all three plans the same negative flag and reached the correct answer only through the inward fallback. At 226 and 237 the successful plans missed by the rule were still moving at the cutoff. One snapshot or short stability window can miss a mug that settles later. The counts of actual support and chosen success indicate how much information there is in the realized future. They do not measure a predictor's ability to anticipate support.

The two early withdrawal cohorts show why the follow-up policy matters. We matched each of 24 branches across controllers. All commands and all commonly logged physical measurements through +32 matched exactly. The support flag agreed in all 24. The endpoint camera/robot bundles matched exactly in 23 pairs. The remaining pair differed by one intensity level in one right-camera color channel. Changing the later withdrawal converted **16 of 24** failures into completions. These cohorts share starts and should be compared in pairs, not pooled as independent episodes. [Earlier withdrawal comparison](../mug_release_servo_2026-11-16/README.md)

## Research decision

The part worth pursuing is whether a predictor can tell, **before opening**, when an inward move will send the mug away from support and when it will bring it onto the tray. The prediction target is the difference between alternatives, including its direction in cases where the choice matters. Average image or position error alone cannot tell us that.

This bank contains one gain above always-inward. On the independent eight starts even an outcome-informed chooser cannot add another completion. Moreover, a previously frozen rule using only recent hand/command history already picked lower at 226 and did worse elsewhere. That makes 226 a diagnostic example and a weak basis for claiming that foresight is necessary. A decisive test needs multiple independent starts with opposite successful actions, the same opening schedule and the same follow-up controller. Compare a forecast made before acting with a direct current-observation-plus-action choice on exactly those starts. Report the fraction of starts offering any opportunity, gains and losses over the fixed reference, and the full unfiltered success rate. [Earlier direct references and replication](../mug_release_replication_2026-11-16/README.md)

The analysis covered 120 primary saved trajectories in five cohorts. Exact replays were excluded. Source hashes, gripper schedules, common within-start histories and native outcomes were checked. An independent recomputation verified all 240 physical flags and 120 native outcomes. No new task trials, model training or Cosmos inference ran. [Analysis](analyze.py) · [Numerical results](results.json)
