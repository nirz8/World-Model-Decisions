# When a better forecast changed the wrist choice

**On 64 new simulated cabinet starts, forecasting farther ahead fixed ten wrong choices and broke none.** The robot chose between continuing straight and turning its wrist away. We predicted how far the door would open under each action, then picked the action predicted to open it farther in both conditions. Both actions were executed at every start after all predictions and choices had been saved. [Registered experiment](right-confirmation.md) · [Pre-execution audit](late-right-confirmation-seal-audit.json)

![Forecast accuracy, choice success and actual trajectories at start 7001](confirmation-results.png)

## What improved

The two physical predictors learned from the same 12 controlled starts, using the same approach settings and interpolation method. One predicted the door at command 32 and the other at command 64. The later forecast used only information available when the wrist choice was made. Against the same measured command-64 opening difference between the two actions, the early estimate missed by 8.11 percentage points on average and the later estimate missed by 4.82. Error fell on 53/64 starts. The mean reduction was 3.29 points (stratified 95% bootstrap interval 2.52 to 4.06). An independent interpolation implementation reproduced all 512 frozen forecast and baseline values exactly. [Forecast comparison](late-right-confirmation-confirmation-results.json) · [Interpolation audit](late-right-confirmation-interpolation-audit.json)

| Pre-action choice method | Successes out of 64 |
|---|---:|
| Choose the more open door forecast at command 32 | 27 |
| Choose the more open door forecast at command 64 | **37** |
| Directly estimate each action's chance of success from the local depth experiment | 26 |
| Directly estimate the maximum opening each action will reach | **37** |
| Add raw Cosmos pictures to the local success-rate chooser | 34 |
| Exchange the two actions' Cosmos pictures for that chooser | 34 |
| Give that chooser current pictures through its fitted current-image control | 36 |
| Give it calibrated Cosmos estimates / the matched estimates without generated images | 37 / 37 |
| Best achievable by either wrist action | **37** |

Fourteen starts required continuing straight and 18 required turning away. Both actions finished at five starts and both failed at 27. The longer forecast changed 18 choices. Ten changes turned failure into success and the other eight had equal outcomes. That is a gain of 15.6 percentage points across all 64 (stratified paired bootstrap 95% interval 7.8 to 23.4, two-sided exact paired test *p* = 0.00195). The conservative paired interval was 0.3 to 28.5 points. All ten fixes occurred in the 32 space-filling starts (15→25). The two horizons chose identically on the 32 deliberately selected uncertain starts (12→12). The single-number peak-opening predictor made exactly the same choices as the longer forecast on all 64. [Physical grades](late-right-confirmation-audit.json) · [Paired results by sampling group](late-right-confirmation-confirmation-results.json)

## Why the additional forecast time helped

At three of the ten fixes, the wrist action that eventually succeeded actually had the door less open at command 32 and more open by command 64. At start 7001 it went from 1.05 points behind to 13.77 ahead. At the other seven fixes, the winning action already led at 32, but the early predictor ranked it incorrectly. The measured command-32 hinge ranked 29 of the 32 sole winners correctly. The measured command-64 hinge ranked all 32 correctly. [Case-level mechanism audit](late-right-confirmation-mechanism.json) · [Physical trajectories by horizon](late-right-confirmation-horizon.json)

## What Cosmos contributed

The raw five-step images raised the depth-informed binary chooser from 26 to 34 successes. When we assigned each action the other action's pictures, 63/64 choices stayed identical. At the one change, 7051, both wrists failed to finish. The stronger direct peak-opening chooser reached 37 on its own and 37 with raw Cosmos pictures. Correct and exchanged pictures gave identical choices for that chooser on every start. The raw image reader estimated a mean absolute action difference at command 32 of 0.011 opening points against 2.73 points measured. This comparison supports an effect of the scoring pipeline and supplies no observed completion gain attributable to the plan-specific generated images. [Image controls and disagreement cases](late-right-confirmation-action-attribution.json) · [Physical readout from generated images](late-right-confirmation-forecast-results.json)

The reader estimated opening from the recorded endpoint pictures within 1.33 points on average. It got the direction right on all 27 action pairs separated by at least two opening points. The depth-informed chooser given those recorded pictures selected all 37 available successes. [Recorded endpoint check](late-right-confirmation-results.json) · [Matched scorer on recorded and exact states](late-right-confirmation-confirmation-results.json)

**The research conclusion is specific to this decision.** A forecast can improve choices when it gets the relative consequences of the actions right at a useful time. Here a scalar prediction of peak opening captured the same benefit. The experiment used a simulated right cabinet, a fixed continuation, and a sampled range of approach depths, heights and lateral positions. It establishes transfer under these conditions and leaves open where detailed visual futures add value beyond a strong direct outcome predictor. [Earlier qualification and controlled interventions](README.md)
