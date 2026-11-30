# Cabinet commissioning found zero achievable successes

Across four simulated starts, neither keeping the grip nor re-seating it opened the door to the native 90% threshold. The best result was 87.34%. Even a chooser that knew both outcomes in advance would have completed 0/4. We stopped at the commissioning gate. The 24-start direct-chooser fit, 16-start opportunity screen, Cosmos forecasts and 64-start comparison were not run. [Experiment plan](../../docs/CABINET_FUTURE_CHOICE_PLAN_2026-11-29.md)

| Start | Hinge | Maximum opening, keep grip | Maximum opening, re-seat | What happened |
| --- | --- | ---: | ---: | --- |
| 6100 | Left | 86.44% | 84.19% | Both branches ended with the fingers still contacting the handle. |
| 6101 | Right | 0.00% | 0.00% | The common approach finished 43.9 mm from the camera-estimated grip point. Neither branch made finger-to-handle contact. |
| 6102 | Left | 87.34% | 84.54% | Both reached their maximum at the end of the run and still had handle contact. |
| 6103 | Right | 78.95% | 78.67% | Both stayed in contact at the end. Opening levelled off before reaching the threshold. |

![Native door opening by command for the two plans at all four starts](commission-opening.png)

The gripper reached the camera target within 3.1 mm on three starts. The two left-hinged starts suggest testing whether more travel would help. From the verified grasp at 6102, extend the final moving arc before the stationary hold and measure whether the door crosses 90%. At 6101, compare a re-seat guided by the current wrist view with the present fixed displacement. These would be new controller-development tests. Before using this task to evaluate predictions, both plans must demonstrate a native completion, with distinct starts where a choice can matter.

## Execution record

The native default door sampler included a microwave during the reset-only survey. We selected two existing single-cabinet fixtures with opposite hinge orientations, kept the four assigned seeds, and verified the instruction and native fixture class. The approach used a point marked on the handle in the reset cameras, triangulated from the two views. It ran for 128 commands before the choice. Each candidate then had 32 branch-specific commands and the same 128-command continuation. Door telemetry and finger contacts were used for grading and diagnosis. [Commissioning protocol](protocol.md) · [RGB landmarks](landmarks.json)

The DGX saved each candidate's commands before execution. Two technical launches stopped at reset-image identity checks. At 6101, the isolated resets had identical physical states and a one-count intensity difference in six channels across two pixels in one image. We used the keep branch's pre-choice camera bundle for both candidates and compared their physical state and numerical commands at the actual decision point. [Raw run files and stopped-launch logs](../../outputs/cabinet_choice_2026-11-29)

The audit independently recomputed native success from the hinge traces. The common approach matched exactly within each pair, and both 6100 repeats reproduced their full physical traces. Of 60 paired camera checks, 52 matched pixel for pixel. The largest difference in the other eight was one intensity level. [Audited outcomes](commission-results.json) · [Audit code](audit.py)
