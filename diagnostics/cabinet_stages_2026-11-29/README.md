# Does an action-conditioned cabinet forecast add successful choices?

**Independent 64-start result.** Predicting the difference between the wrist plans through command 64 reduced error from 8.11 to 4.82 opening points and fixed ten choices, taking successful finishes from 27 to the attainable 37. Direct peak-opening prediction made the same 64 choices. Correctly assigned and exchanged raw Cosmos pictures each gave 34 successes on the local binary chooser. [Read the short confirmation report](confirmation-summary.md).

The project asks when better world-model predictions translate into better physical decisions. Here both choosers see the starting cameras, robot history and candidate commands. The tested addition is the predicted future for each candidate. A physically consequential choice, mistakes by the direct chooser, and useful evidence in the future views are separate requirements. [Staged design](../../docs/CABINET_FUTURE_CHOICE_PLAN_2026-11-29.md)

Door opening is reported on the simulator’s scale. A 90° hinge rotation is 100%, and native completion begins at 90% (81°). Both candidate plans are graded by the same time limit.

## Recheck the final result from saved runs

The [64 assigned starts](late-right-confirmation.json), [choices saved before execution](late-right-confirmation-pre-execution.json), [per-start choices and scores](late-right-confirmation-confirmation-results.json), and [case-by-case explanation of the switches](late-right-confirmation-mechanism.json) are in this directory.

The workstation’s Git-ignored `outputs/` directory holds the larger artifacts. In `cabinet_latebank_2026-11-29/results/<seed>/`, `prepare/` contains the starting observations and commands, and `continue/result.json` and `steer/result.json` contain the two measured trajectories. The confirmation seeds are 7000–7063. The 12 development settings used for interpolation are in `cabinet_grid_2026-11-29/results/`. The generated pictures and encoded recorded views are in `cabinet_vision_2026-11-29/results/` under the three directories containing `late-right-confirmation`. The [coordinator](right_challenge_coordinator.py) records the execution sequence.

From the repository root, run the following local checks against those saved files. The first checks the fingerprints and timing, the second reconstructs the interpolation from the development traces, and the third recalculates the paired results. They require the saved outputs and the project’s Python analysis dependencies.

```bash
cd diagnostics/cabinet_stages_2026-11-29
python3 late_seal_audit.py late-right-confirmation
python3 interpolation_audit.py late-right-confirmation
OPENBLAS_NUM_THREADS=1 python3 right_confirm.py grade
```

## Clearance and the first sole winner

At development start 6101, the recovered grasp opened the right-hinged cabinet to 78.71% with the original wrist rotation and 81.60% at half the rotation rate. Holding wrist yaw fixed after the first 22-degree arc delayed the first refrigerator contact from command 119 to 154. The door passed the native 90% requirement at command 139. Translations, grip timing and time budget matched. The original missed-grip branch given the same 140 follow-up commands stayed at 0%. The full original physical trajectory reproduced exactly in the control. [Protocol](protocol.md) · [Audited outcomes](yaw-results.json)

## Fresh starts

Across eight fresh exploratory starts there were four re-seat-only successes, one keep-only success, three starts where both worked, and zero where neither worked. Always re-seating reached 7/8 and eight were achievable. At 6202 keeping the grip opened the door farther by step 32, then stalled at 16.7%. Re-seating reached 94.1%. At 6207, keeping reached 96.3% and re-seating stalled at 84.3%. These selected controller-development conditions establish opposite winners. They do not estimate an advantage for Cosmos. [Exploration protocol](explore.md) · [Paired cases](explore-results.json)

![Wrist views and physical opening for the two opposite winners](opposite-cases.png)

The 24 development, 16 qualification and 64 confirmation starts were assigned prospectively. The full native opening threshold and 166-command window from exploration are fixed. The independent readout comparison uses only development data for fitting. [Sampling and evaluation](bank.md)

## Direct reference and future-camera readout

The 24 development starts gave one keep-only win, ten re-seat-only wins, seven ties in which both completed, and six starts where neither completed. Always re-seating reached 17 of 18 achievable successes. A development-informed rule reached all 18. It keeps a grip on the right cabinet if the wrist-derived horizontal correction is at most 15 mm and re-seats in the other cases. This rule was selected against fixture-only, command, geometric and frozen visual-encoder alternatives. Its independent test uses all 16 qualification starts. The 16 direct choices and the capacity-matched current-image choices were saved before either route was executed. [Development audit](development-audit.json) · [Readout fit](development-fit.json) · [Sealed choices](qualification-choices.json)

When evaluated with entire development starts held out, the camera readout estimated actual opening at step 32 within 1.76 percentage points on average and classified two-finger handle contact correctly on 44/48 endpoints. With copies of the current images the corresponding figures were 3.97 points and 39/48. This measures what the recorded pictures reveal. It is separate from the effect of generated pictures on plan selection. [Frozen methods and data fingerprints](prequalification-freeze.json)

## Independent qualification

The sealed direct choices completed 12/16, with 13 achievable. One start required keeping, seven required re-seating, five allowed either and three allowed neither. Always re-seating also reached 12, via different choices. The frozen chooser supplied with recorded step-32 views reached 12, with zero fixes and zero breaks. Its opening estimates were within 0.78 percentage points on average. It identified the direction of the opening difference in all 14 pairs with at least a two-point physical difference. Current-only and exchanged views each also gave 12. The 64-start confirmation for this initial grip setup did not qualify. [Qualification outcomes and scores](qualification-results.json) · [Independent trace audit](qualification-audit.json)

At the only direct error, 6413, keeping had opened the door farther at step 32 and still led at step 116. Re-seating overtook it at step 123 and eventually finished. At 6409 keeping had much the same early lead and was the only plan to finish. A retrospective rule picking the physically more open door reached 12 at steps 32 through 116, then 13 at step 128. Substituting true early physical measurements into the fitted score did not rescue 6413. These checks separate an accurate reading of an early future from a useful action ranking. [Measured horizon comparison](qualification-larger-opening.json) · [Fitted physical controls](qualification-physical-diagnostic.json)

![Opposite winners with similar early progress at independent starts 6413 and 6409](qualification-opposites.png)

Two follow-ups address different questions. The saved qualification inputs can quantify how much plan-specific movement Cosmos actually predicts, while a later 32-command wrist intervention tests whether the relevant collision or grasp loss can fall inside the forecast horizon. [Saved-forecast scope](if-qualification-fails.md) · [Later intervention](late-protocol.md)

## What Cosmos predicted for the original grip decision

All 192 generated futures were evaluated on the same 16 qualification starts. The actual grip plans differed by 5.95 percentage points of door opening on average at step 32. The one-step and five-step Cosmos forecasts implied differences of only 0.59 and 0.55 points. Among the 14 clearly separated pairs, their forecasts got the direction right in 3 and 4 respectively. The same reader got all 14 right from the recorded images. Five denoising steps reduced the mean error in the signed difference by 0.04 points relative to one step (paired 95% bootstrap interval −0.03 to +0.11). Neither setting demonstrated a reliable improvement. Both made the same 16 choices as the direct chooser, for 12 successes and one achievable miss. Exchanging the predictions also left the choices unchanged. These are saved-input diagnostics for this cabinet decision. [Forecast outcomes](qualification-forecast-results.json) · [Physical errors and controls](qualification-forecast-diagnostics.json)

![Door-opening differences estimated from Cosmos and recorded views across the same 16 starts](grip-action-effect.png)

## Moving the decision closer to the consequence

With the door already moving, the robot can continue the wrist motion or turn it away from the refrigerator for 32 commands. Subsequent actions are identical. In development example 6302 only turning away finished. At 6313 only continuing finished. Both doors were about 65% open at the decision. The separate wrist study measures whether future views of progress, slipping and obstruction can distinguish such cases. [Commissioning](late-commissioning.json) · [Independent wrist protocol](late-bank.md) · [Forecast and matched supervision controls](late-prediction.md)

All 24 development pairs passed checks on the shared physical starting state, all three starting camera views, past robot history, the isolated wrist intervention and the common 50-command continuation. The native grades give four continue-only, four turn-only, 14 both and two neither. Always taking either single action succeeds on 18 of the 22 attainable starts. Choosing by fixture succeeds on 21. The selected direct visual model also succeeds on 21 in leave-one-start-out development comparisons. The calibrated handle locator supplied an additional position estimate on 12/12 right and 0/12 left fixtures. Both choosers still received the left fixture's current RGB and robot history. Exact step-32 opening ranks the winner above the loser in six of eight sole-winner pairs, compared with eight of eight at step 64. This motivated the prospectively sealed longer-horizon projection. [Development physical audit](late-development-audit.json) · [When the winning door takes the lead](late-development-horizon.json)

![Measured door opening in two matched examples with opposite wrist choices](wrist-opposite-winners.png)

The full 480 later-wrist futures (24 development and 16 fresh starts × two actions × two denoising settings × three seeds) passed command and output checks. All fresh direct, forecast and horizon choices were saved before branch execution; the DGX receipt found zero fresh branch outcomes then. The frozen raw forecast chooser agrees with direct selection on all 16, and the calibrated chooser changes one choice. The simpler larger-opening rule changes seven choices under the same calibration. [Sealed wrist choices](late-qualification-forecast-choices.json) · [Sealed projections](late-qualification-projection-choices.json) · [Timestamp and hashes](late-pre-execution-receipt.json)

## Independent wrist decisions

Three of the 16 fresh starts required continuing, three required turning, nine allowed both, and one allowed neither. The trained direct chooser captured all 15 achievable completions. The one-step and five-step raw futures and their exchanged control led to the same 16 choices as the direct chooser. The calibrated forecast changed its choice at 6600, where either action worked. The 64-start balanced wrist confirmation therefore had zero direct mistakes to investigate in qualification. [Paired physical audit](late-qualification-audit.json) · [Generated futures and comparisons](late-qualification-forecast-results.json)

Calibration did genuinely improve a physical prediction. Mean absolute error in the signed continue-minus-turn opening difference at command 32 dropped from 1.86 to 1.01 percentage points. Fourteen of 16 starts improved, with a paired 95% bootstrap interval of 0.46–1.17 points for the reduction. One to five denoising steps alone produced no such improvement. This calibration corrects the physical quantities read from the generated pictures. Its accuracy is measured in physical opening units.

With the prespecified simple rule “choose the door forecast to open farther,” five-step Cosmos selected 12 successes. Calibration selected 14, fixing 6605 and 6609 and breaking none. A pre-action projection from the same information to command 64 picked one more successful action, reaching 15. At both horizons the predictor trained on the same real motion without generated images made exactly the same choices as its calibrated Cosmos counterpart. The command-64 correction versus the command-32 forecast had one fix and zero breaks. Its aggregate advantage in step-64 prediction error was uncertain. These comparisons show how a measured gain can change useful choices under one scorer while a strong direct scorer already captures every available success. [Horizon forecasts and paired intervals](late-qualification-projection-results.json)

The conditional crossover holds the approach settings fixed while changing the simulator reset, then holds the reset fixed while changing the approach settings. Its two historical examples differ in both. It measures arm configuration and the identity of the first colliding links to identify what kind of variation is worth testing against the direct chooser. [Crossover and grid design](right-contact-design.md)

Across these independent wrists the recorded-camera reader estimated actual door opening within 0.62 percentage points on average and got all three physically separated (at least two points) pairs in the right order. Choosing the door observed farther open at command 32 gave the same 14 successes as choosing by the exact hinge. The hinge at command 64 gave 15. [Frozen scorer on recorded views](late-qualification-results.json) · [Same opening rule across predicted and recorded evidence](late-qualification-progress.json)

![Forecast accuracy and completions under the larger-opening rule on 16 independent wrist decisions](independent-wrist-results.png)

## What caused the opposite winners?

Exchanging the complete approach settings reversed the winner on both original simulator resets. With the 6302 settings, turning away finished on both resets and continuing stalled at about 84%. With the 6313 settings, continuing finished on both and turning away stalled at about 88%. All four diagonal branch trajectories reproduced the historical hinge, contacts and hand path exactly. Each condition kept the original grip. The early obstruction in the 6302 straight trajectory was contact between the gripper housing and the refrigerator at wrist command 26. The six crossed height comparisons separate individual approach settings inside that controlled region. [Crossover measurements](right-contact-crossover-results.json) · [Controlled settings](right-contact-grid.json) · [Conditional independent challenge](right-challenge.md)

On the 12-cell same-reset grid, increasing grip height by 13 mm reversed the winner in zero of six matched pairs. Changing approach depth did reverse it. At −1 mm all four settings required turning away. At +3 mm all four required continuing straight. At +7 mm neither action finished at any setting. Each action began with the door about 65% open. With the shallow approach the straight wrist contacted the fridge at command 26. With the deep approach both plans lost two-finger contact by command 22. The six height comparisons share one native reset; the separate crossover replicated the settings-dependent reversal on two resets. [Matched grid results](right-contact-results.json)

The new right-cabinet challenge interpolates between these depths on 24 distinct resets. Twelve settings cover the grid's interior, and twelve target model disagreements or near-ties. Seven of the difficult settings fall near the deep edge where neither grid action finished. Keeping these assignments tests whether a near-tie represents two plausible successes or two failures. The additional direct reference knows the commanded depth. The same direct scores can then receive either current images or Cosmos's action-specific predictions. All choices are sealed before either route is executed on these starts. [Challenge plan](right-challenge.md) · [24 assignments](late-challenge.json)

## Independent challenge and the confirmation question

The 24 targeted starts offered 15 achievable successes. Six required continuing, eight required turning, one allowed either, and nine allowed neither. The broad-bank direct chooser turned on all starts and completed nine. Interpolating the binary outcomes from the local depth grid completed ten. Adding raw Cosmos to those depth-informed scores completed 14, fixing four and breaking none. Exchanging the two actions' pictures gave identical choices on every start. Current-only pictures, calibrated Cosmos, and the matched model without generated pictures each selected all 15 successes. At the deep boundary all seven targeted starts gave two failures. At the shallower boundary the depth-informed binary chooser found only one of five achievable successes. Keeping all 24 exposes both kinds of uncertainty. [Per-region results](late-challenge-depth-diagnostic.json) · [Paired direct and projection results](late-challenge-grid-results.json)

The same set provided a separate positive prediction test. Models trained on the identical 12 grid cells forecast each door's physical opening at command 32 or at command 64. Against the same actual command-64 difference, the later forecast reduced error from 8.51 to 5.30 points (19/24 starts improved). Choosing the more open predicted door then reached 15 versus 11, fixing four and breaking none. A direct regressor trained on the maximum opening reached by each plan also captured all 15 successes. The 64 fresh right-cabinet starts test whether this forecast gain and the competitive direct result replicate, and whether adding the correct Cosmos pictures helps beyond exchanging them. This is a confirmation of the targeted physical comparison, separate from the two balanced banks. [Frozen confirmation protocol](right-confirmation.md) · [64 independent assignments](late-right-confirmation.json)

Replacing predicted opening, two-finger contact and obstruction with the exact simulator values at command 32 still selected nine successes with the broad-bank direct scores and 15 with the local depth-informed scores. On the local binary scores, removing the five-step prediction's action difference entirely also retained its 14 successes. The recorded-view reader located the direction of the opening difference in all 11 pairs separated by at least two points. These diagnostic substitutions isolate the importance of the starting scores and the weak action-specific signal in the generated estimates. [True-state attribution](late-challenge-truth-attribution.json) · [24-start timestamp and pairing audit](late-challenge-seal-audit.json)

![Actual depth-dependent actions and chooser outcomes on the independent challenge](right-challenge-results.png)
