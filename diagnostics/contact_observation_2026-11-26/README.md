# Did seeing first contact rescue the choices at 5003 and 5019?

**Neither chooser rescued an original mistake using the contact observation.** In the continuous experiment, the common approach changed the physical result. Tight and wide both finished successfully at 5003 and 5019. In a separate simulator comparison that preserved the exact historical pushes, adding the probe measurements to the original frozen choosers left both picking the failed tight push at both starts.

Across the continuous test, **34 of 64** start–goal decisions had a successful continuation. Both start-only choosers reached **33**. Updating the forecast with contact gave **31**, while the direct chooser with contact reached **29**. Neither update fixed a wrong choice. Both start-only methods had already found every available success except 5013 on the outer target.

## What happened to the two earlier failures?

The outer target accepted a block centre strictly between **65 and 75 mm**. The physical probe used the first 16 commands of the wide push. Both methods observed the same contact and chose immediately afterward. Wide continued exactly as before. The revised tight continuation rejoined the original tight commanded displacement at step 26. The robot experienced a different contact history on its way there.

| Start | Original tight finish | Tight after the shared approach | Wide finish | Effect of the contact information |
| --- | ---: | ---: | ---: | --- |
| 5003 | 63.75 mm, outside | **68.93 mm**, inside | **71.15 mm**, inside | The forecast switched from wide to tight. Both succeeded. The direct chooser kept tight. |
| 5019 | 51.82 mm, struck the post at step 38 | **72.15 mm**, inside, cleared the post by 15.40 mm | **74.58 mm**, inside | Both choosers picked tight with and without contact. |

![Original and revised tight paths beside the unchanged wide push at both starts](contact-and-continuations.png)

The dotted line is the decision at step 16. The cross marks the historical post strike. The revised tight path succeeded at both starts regardless of which information the chooser received. Across the whole bank the change of approach reduced the attainable count from 41 to 34, so its physical effect also depended on the start and goal.

## What the same observation added

All 48 development and evaluation starts had verified gripper–block contact between commands 10 and 14. Both named cases first touched at 13. A single bundle contained the initial, step-12, step-14 and step-16 views and robot observations. Both choosers received that bundle and the same prospective commands and goal. The direct readout used forward and sideways movement, change in heading and recent sideways movement measured from the two front cameras. The matched forecast update used exactly those same four features. The native Cosmos update also consumed the step-16 observation and the next 32 proposed commands, so its forecast endpoint moved from step 32 to step 48. The same-image comparison isolates the contribution of the four contact features.

| Chooser | Successful choices / 64 | Fixed / broken versus its start-only version | Mean final sideways error |
| --- | ---: | ---: | ---: |
| Direct, starting view | 33 | — | 2.28 mm |
| Direct, with shared contact measurements | 29 | 0 / 4 | 2.66 mm |
| Forecast, starting view | 33 | — | 2.18 mm |
| Forecast, same generated images plus contact measurements | 28 | 0 / 5 | 2.59 mm |
| Forecast regenerated from the contact observation, without the four added features | 33 | 0 / 0 | 2.16 mm |
| Forecast regenerated from contact, with the four features | 31 | 0 / 2 | 2.45 mm |
| Fixed tight for inner, wide for outer | 28 | — | — |
| Best attainable from both executed continuations | **34** | — | — |

The full forecast update changed five choices. The two consequential changes were 5017 and 5025 on the outer target, both from successful tight to failed wide. The direct update changed seven choices, with additional losses at 5010 and 5016. The full forecast did two completions better than the direct chooser after adding contact. Both scored below their own start-only versions. The descriptive paired 95% intervals for the full forecast and direct updates were −7.8 to 0 and −14.1 to 0 percentage points, respectively, resampling mirrored geometries within the two sampling groups. All 64 decisions remain in those comparisons.

**Readability and motion accuracy differed.** All three camera measurements were readable on all 48 starts. On the 32 evaluation starts the camera-derived forward displacement from steps 12 to 16 tracked the physical displacement with correlation 0.93 and mean absolute error 1.97 mm. Sideways displacement had correlation −0.20 and mean absolute error 2.84 mm. This gives a concrete reason to validate the motion measurement before relying on these features again. The experiment does not establish how much of the loss came from measurement error versus fitting four extra features on 16 development starts. [Comparison with the recorded physical prefix](prefix-audit.json)

## Exact historical plans

The historical tight and wide commands differed from command 1. Using either route's later contact as a common pre-choice observation would give the selector branch-specific information. As a separate diagnostic, we used the common probe observation and evaluated what each choice would do **after restoring the original starting state**. This comparison uses the archived outcomes and requires a simulator reset.

| Exact-plan comparison | Starting information / 64 | With contact / 64 | Result at 5003 and 5019, outer goal |
| --- | ---: | ---: | --- |
| Previously frozen finish forecast, adding only the unexpected part of the probe response | 39 | 38 | Picked tight and failed at both, with or without contact |
| Previously frozen direct chooser, same update | 39 | 39 | Picked tight and failed at both, with or without contact |
| Forecast recalibrated on the 16 earlier starts | 41 | 39 | Already picked wide at both before receiving contact |
| Direct chooser recalibrated on the same starts | 39 | 38 | Already picked wide at both. Contact changed 5003 back to tight. |

For the frozen controls we subtracted the contact response predicted from initial geometry before fitting a residual update. Turning it off reproduced the previous scores and choices. The recalibrated forecast reached all 41 attainable successes without contact. These are previously studied evaluation cases; an independent test would be needed for a broader claim about recalibration.

## Research conclusion

This test separates the value of **doing** a short approach from the value of **seeing** it. The approach physically removed both named tight-push failures. Observing the contact provided no additional successful choice in the continuous cohort or in the exact-plan controls. The forecast updated from the new images alone matched the start-only completion count. The explicit motion measurements lowered it.

If the project continues with contact, the next useful test is to qualify a more accurate measurement of sideways motion or contact timing on development starts, then check for cases where the current chooser still leaves a successful route unused. This dataset also supports a separate question about why the shared approach cleared the post at 5019.

## Checks and records

Training used 4900–4915. Evaluation used all 5000–5031 and both goals. All evaluation choices were sealed before any revised evaluation tight continuation ran. We generated 432 new Cosmos samples and reused 144 unchanged wide samples at the original observation time across both cohorts. All 384 generated endpoint readings used on evaluation were readable across both observation times. No simulator contact or true block pose entered either chooser.

The common probe exactly reproduced the first 16 recorded wide-trajectory steps on all 48 starts. Every revised tight trial matched its pre-choice camera arrays and physical prefix. Four complete wide replays, including 5003 and 5019, reproduced the archived commands, entire result records, images and substep clearance arrays. The independent audit verified the sealed choices from the scores and recomputed all 256 route–goal grades across the continuous and reset comparisons.

[Protocol](protocol.md) · [Sealed choices, coefficients and input hashes](../../outputs/contact_observation_2026-11-26/sealed.json) · [Receipt before evaluation branches](../../outputs/contact_observation_2026-11-26/receipt.json) · [All results and paired comparisons](results.json) · [Independent audit](audit.py) · [Prior horizon replication](../horizon_replication_2026-11-26/README.md)
