# Can the recorded future correct a saved wrong choice?

The search found two plan comparisons with archived scoring mistakes at the same mug-grasp start, 210. The recorded future corrected a wrong choice introduced by encoding a prediction. The original two-plan mistakes also disappeared when the prediction alone went through that encoder. In the three-grasp comparison, supplying the recorded future made the conditional scorer choose a worse grasp in all three repeats.

## Which decisions could show a correction?

Across six scored comparison families, 28 candidate sets covered 20 distinct starts. Microwave starts 198–205 and 206–209 and both grasp comparisons at 218–221 had equal completion rates among the candidate plans within each start. Start 210 was the only start in these families with an observed difference. The earlier microwave replay at 197 also had tied outcomes. The targeted grasp and placement runs supplied additional differing outcomes, but lacked an archived Cosmos choice for those candidate sets at the matching forecast horizon. The release experiments compared separate geometry-based rules. Cross-plan mismatches deliberately introduced in the sensitivity experiment were excluded. [Search and per-start results](results.json)

A plan's measured utility is the number of its three saved continuations that completed the full task. Each comparison starts after 96 commands. Each recorded future is the robot's three camera views and its nine robot coordinates after the candidate's 32 commands. We held the action, current observation, conditional scorer, and scoring seed fixed within each evidence comparison. Reencoding the saved prediction controls for introducing the recorded future through the image and robot-state encoder. [Protocol](protocol.md)

## Two plans with one and three saved successes

A is the original five-step proposal, and B is the twenty-step proposal. F1 and F20 describe the computational budget for predicting the same future timestamp. Each row below uses the same one-step value scorer. Entries give the chosen plan in scoring-seed order, 405, 406, 407.

| Saved forecast | Original prediction | Reencoded prediction | Recorded future | Choice from mean scores, in the same condition order |
| --- | --- | --- | --- | --- |
| F1 | A, B, B | B, B, A | B, B, B | B → A → B |
| F20 | A, B, B | B, B, B | B, B, B | B → B → B |

All 12 native value calls reproduced their archived scores and full outputs exactly. In both forecast settings, the archived error at seed 405 switched to B with reencoding alone. Replacing that reencoded prediction with reality retained B. For F1 at seed 407, the matched comparison went from A to B, restoring an originally correct choice. The same happened to the F1 mean because the scorer chooses the plan with the higher **average score** across repeats. In the F1 mean comparison the score gap favoring B went from −0.0000054 with the reencoded prediction to +0.0009962 with reality. These settings reuse the same continuations and the same physical endpoint.

## Three competing grasps

The archived joint action/future/value output chose grasp 197 (0/3) over 195 (1/3) and 196 (0/3). The original joint score is produced along with the action. To test substitution we used Cosmos's conditional scoring pass with the same five-step denoising budget. On the supplied prediction it already selected 195. The table gives its mean score over the three scoring seeds. Each individual seed chose the same winner as its mean in every column.

| Saved grasp | Recorded completions | Original joint score | Conditional score on prediction | Conditional score on reencoded prediction | Conditional score on recorded future |
| --- | ---: | ---: | ---: | ---: | ---: |
| 195 | 1/3 | 0.224821 | **0.226657** | **0.227448** | 0.219465 |
| 196 | 0/3 | 0.223472 | 0.225868 | 0.226471 | 0.222388 |
| 197 | 0/3 | **0.224862** | 0.225950 | 0.226684 | **0.222509** |

Here the recorded future reduced average hand-position error from 30.51 to 1.57 mm and average image error from 0.05317 to 0.01183 on a 0–1 scale. Yet the scorer preferred 197 over 195 on real evidence. The earlier task traces give this comparison a physical interpretation. Grasp 195 picked up the mug in all three runs and completed once. The other grasps missed the pickup. The scores do not identify which visual or physical cue drove the ranking. [Original three-grasp experiment](../coffee_plan_comparison_2026-11-09/README.md)

These results show that more accurate short futures can change the chosen plan in either direction on this saved start. Neither comparison establishes a gain over the original averaged selector due to future accuracy. Three scoring seeds measure repeatability on the same start. The real endpoint is available in hindsight and the full-task rankings are based on three continuations per plan.

All 63 conditional score traces passed the action, current-observation, placeholder, conditioned-output and scalar checks. The four original candidate reconstructions matched archived commands, pictures and joint scores. All recorded endpoints reduced both measured errors relative to matched predictions. The single bounded model job finished in 535 seconds and GPU 2 was idle at export. New task collection is paused. [Machine-readable scores and checks](results.json)
