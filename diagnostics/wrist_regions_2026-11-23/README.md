# When a more accurate wrist picture makes the robot choose a missed grasp

Our question is **when does a more accurate prediction of what each action will do help the robot choose a plan that finishes the task?** In saved case 210, correcting the middle third of the wrist image moved the average choice from a pickup to a miss. Correcting the upper and lower thirds together removed a similar amount of pixel error and kept the pickup first. This is a counterexample to using average image accuracy as a measure of decision improvement. It concerns one starting situation and one fixed scoring procedure. [Original research question](../../literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md)

![Two candidate wrist images before and after correction, with the differences in plan scores.](wrist-regions.png)

## What changed the choice?

Each candidate started from the same observation, then executed its own 32 saved commands. Plan 195 picked up the mug on each of three saved continuations and finished once. Plans 196 and 197 missed the pickup and never finished. The scores below come from Cosmos's separate conditional scoring pass. Each plan always kept its own commands, recorded hand state and recorded side views. Only the source of pixels in the wrist image changed. We divided it into equal-height bands with soft edges before looking at any regional scores. The main comparison uses recorded pixels from the **same** action. [Procedure](protocol.md) · [Original task traces](../coffee_plan_comparison_2026-11-09/README.md)

| Part of the wrist corrected | Wrist error removed | Mean choice | Choices in the three scoring repeats | Score of 197 minus 195, × 1,000 |
| --- | ---: | ---: | --- | ---: |
| None | 0% | 195 | 195, 195, 195 | −1.164 |
| Upper | 29% | 195 | 195, 195, 195 | −1.912 |
| Middle | 53% | 197 | 197, 196, 197 | +1.419 |
| Lower | 17% | 195 | 195, 195, 195 | −1.737 |
| Upper + middle | 83% | 197 | 197, 197, 197 | +3.568 |
| Upper + lower | 47% | 195 | 195, 195, 195 | −1.790 |
| Middle + lower | 71% | 197 | 197, 197, 197 | +1.355 |
| All | 100% | 197 | 197, 197, 197 | +3.045 |

Error is mean absolute pixel difference from each plan's own recorded wrist image, averaged equally over the three plans, measured **before** the encoder. Replacing the whole wrist makes this error zero by construction. A positive gap favors 197 over 195. The winner uses all three plans. Middle alone made 197 score above 195 in every repeat. In one repeat the other miss, 196, beat them both. Every combination with the predicted middle chose the pickup. Every combination with the recorded middle chose a miss.

We also exchanged regions between the two **recorded** images for 195 and 197. The third plan kept its own score throughout. This tested whether differences between the two recordings could themselves move the ranking.

| Region exchanged between the recordings | Mean choice | Score of 197 minus 195, × 1,000 |
| --- | ---: | ---: |
| None | 197 | +3.045 |
| Upper | 196 | −1.310 |
| Middle | 196 | −3.203 |
| Lower | 197 | +5.054 |
| Upper + middle | 195 | −8.265 |
| Upper + lower | 196 | +0.099 |
| Middle + lower | 196 | −1.694 |
| All | 195 | −6.179 |

All three scoring repeats agreed on each exchange winner. Swapping the middle alone put 195 above 197, while 196 still ranked first. Swapping upper and middle together made the pickup win the full choice. This matters whenever we use a pairwise score change to explain a decision with more than two candidates.

The middle shows parts of the mug, its handle, the gripper and the counter. The cup also differs in apparent size and position. A band correction changes these features together. Blending mismatched parts can create an unusual-looking mug. The all-predicted-wrist and all-recorded-wrist comparisons reproduce the reversal without a within-wrist seam. These experiments identify influential pixels. The feature the scorer reads and its reason for associating that feature with future task success remain open.

## What this tells us about better predictions

| Question | What the project can say so far |
| --- | --- |
| Does the scorer use a predicted future at all? | Yes, for these saved conditional choices. Holding the current observation and action fixed while changing future evidence can change both scores and the winner. [Saved swaps](../future_sensitivity_2026-11-16/README.md) |
| Does more accurate evidence move the choice toward success? | It can move in either direction. In a different two-plan comparison at 210, recorded futures widened the score lead of the better plan nearly fourfold. That plan already won. In the three-grasp comparison here, a more accurate wrist moved the choice to a miss. The two comparisons share a start. [Matched accuracy test](../future_accuracy_2026-11-22/README.md) |
| Does a better picture of pickup identify the plan that will finish? | Pickup and completion can come apart. We joined the measured pickup at step 192 with the full-task outcomes for the same 12 original-plus-hold, rim and handle plans at starts 218–221. At 218, 220 and 221, only the targeted plans picked up the mug, and every plan failed to finish. At 219, all three picked it up, and only original-plus-hold finished (3/3). Perfect knowledge of the pickup label alone leaves the important choice unresolved. [Pickup measurements](../targeted_grasp_2026-11-12/README.md) · [Same plans followed to completion](../grasp_completion_2026-11-12/README.md) |
| Has improving a predictor before the robot acts increased completion beyond a simple choice? | This remains open. The recorded future is available only after execution. In the independent release comparison, always moving inward and using actual future measurements both reached the best available 6/8. In the search of six saved scored experiment families, just one of 20 distinct starts had different observed completion rates among its candidate plans. [Release replication](../../docs/MUG_RELEASE_STUDY_CONCLUSION_2026-11-16.md) · [Saved opportunity search](../wrong_choice_2026-11-22/README.md) |

The originally deployed continuation proposes one action chunk and executes its prefix. These interventions tell us what its **conditional scorer** does when explicitly asked to compare fixed candidates. The scorer estimates eventual return. The 32-command image captures an early part of that task, and the three continuations per grasp only estimate completion. A penalty for an image of a real pickup does not by itself reveal a misunderstanding of grasping or establish a population-wide error.

## A future that identifies all four winners

We also checked the saved rim and handle plans from 218–221 under the same feedback placement controller with its more permissive release condition. Both grasps picked up the mug at all four starts. Only rim finished at 218. Only handle finished at 219, 220 and 221. Always choosing handle gets 3/4, leaving one opportunity for an informed choice to do better. Each cell represents its original deterministic execution. [Paired controller outcomes](../placement_repair_2026-11-15/README.md)

We checked whether the mug was in the target region, touching the machine, steady over eight frames, off the counter and clear of the measured two-finger grasp. We used the same rule at step 384 (the beginning of the release phase) and step 416 (32 commands later). None of the eight trajectories had yet finished at 416. This is a simulator measurement of an early physical event. A camera-only scorer would have to infer it.

| Information used to compare rim and handle | 218 | 219 | 220 | 221 | Selected completions |
| --- | --- | --- | --- | --- | ---: |
| Fixed handle | Handle | Handle | Handle | Handle | 3/4 |
| Mug condition at step 384 | Tie | Tie | Tie | Tie | 3/4 with handle fallback |
| Mug condition 32 commands later | Rim | Handle | Handle | Handle | 4/4 |
| First gripper command after step 384 requests opening | Rim | Handle | Handle | Handle | 4/4 |

The later physical measurement distinguished all eight trajectories. So did the simpler check of whether the placement controller requested opening on its very first command. We checked that command after seeing how well the physical measurement performed and verified its numerical value against the saved command arrays. The controller uses privileged geometry to decide when to open. Its first command already carries information that appears later in the future. The phase-start poses differ between rim and handle because the grasps have already happened. The opening command is available at release time and unavailable at the original grasp choice. This comparison explains how a future can contain outcome information yet add no choice advantage at a particular decision time. The four starts and their final outcomes were previously known. [Physical measurement and timing](placement_check.md) · [All eight trajectories and flags](placement-results.json)

## The next research test

End the spatial search on 210 here. The question worth testing is **when two plans issue the same opening command, does more accurately predicting whether the mug stays supported help the robot choose the plan that completes the task?**

1. Start with the archived same-schedule release trials. Use all the saved starts. The known examples 226 and 228 require opposite corrections. The replication block already allows a fixed inward choice to reach its ceiling. Identify where there is genuine room to improve over both a fixed action and a rule using current observations and planned commands. Treat the limited number of such starts as a limit on what can be concluded. [Saved release study](../../docs/MUG_RELEASE_STUDY_CONCLUSION_2026-11-16.md)
2. At a genuinely shared decision, check if the measured physical difference is visible within the declared forecast horizon and before completion. Compare candidate mug motion and support against recorded trajectories, then test whether a reader given the recorded observations can rank the candidates. If the event occurs outside the forecast window, a sharper endpoint at the old time cannot show it directly. The 96-command rim and handle grasps above illustrate this issue. Their first 32 commands end at alignment, before the fingers close.
3. Once a reader can use the recorded evidence, compare two predictors that can run before the robot acts. Give them the same current observations and plans. Verify on held-out starts that the upgraded predictor forecasts the *difference between candidates* more accurately. Hold scorer, actions and follow-up policy fixed. Count both improvements and regressions in chosen-plan completion against the original predictor, the fixed action and a direct current-observation-plus-action scorer. If measured prediction accuracy improves while completion stays level despite room to improve, that is an informative negative result for this predictor and decision.

Both bounded scoring jobs finished. All 114 scores passed the independent input/readout checks. All 24 archive controls reproduced the full output exactly. The three scoring seeds reuse the same one start. This run used saved data throughout, with zero new task trials. [Complete numerical results](results.json) · [Verification code](analyze.py)
