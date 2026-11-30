# What prevented the two cabinet starts from succeeding?

Both original plans could open the left-hinged cabinet at 6102 once their common pull went farther. At the missed-grip start 6101, wrist-guided re-seating and time to finish closing recovered a working grip. The robot pulled the door to 78.7% before the motion levelled off. The native task requires 90%. Across these two selected starts, changing the grasp still gave the chooser zero extra completions over always keeping the grip with the extended pull. [Original commissioning](../cabinet_choice_2026-11-29/README.md)

![Two sets of opening curves and the wrist image used for the grip correction](cabinet-tests.png)

## Pull length at 6102

We replaced 12 of the 16 final stationary commands with movement along the same arc and kept the 160-command budget. The hinge, contacts and finger-pad positions matched the original through command 144 for both branches. Keeping the grip raised the maximum opening from 87.34% to 92.36%, crossing 90% at command 151. Re-seating raised it from 84.54% to 92.56%, crossing at command 154. Both fingers contacted the handle when each branch succeeded. This isolates insufficient pull travel at this start. [Six-run protocol](protocol.md) · [Per-plan results](results.json)

## Grip position and timing at 6101

At the decision point one finger was touching the adjacent microwave, and neither finger was on the handle. We read the wooden bar in the current wrist image, used the original stereo estimate for depth and height, and commanded approximately 39 mm of sideways correction and 24 mm toward the cabinet. The fixed-offset control used the same release, reposition, close and pull sequence with the smaller nominal correction. At command 20 the camera-guided pad midpoint was within 10 mm of the visual target, compared with 37 mm for the fixed-offset version. This measures distance to the estimated grip point. The simulator separately recorded zero handle contacts during either of these two runs.

The wrist-guided fingers were still closing at command 20 when the first pull began. This prompted a separate four-run timing test. Both timings got the same 172 commands. We moved 12 stationary close commands from after the pull to immediately before it. Native success was checked through command 160 and through command 172. [Timing protocol](closure-protocol.md) · [Timing results](closure-results.json)

With the early wait and wrist guidance, the first finger contacted the handle at command 22 and both fingers were on it before the pull. Moving the same wait to the end left the door closed. The fixed-offset control also left it closed with an early wait. The guided early-wait run retained some handle contact through its final step. At command 119, when the door was 77.54% open, the arm link near the wrist first touched the refrigerator. The door subsequently peaked at 78.71%, with that contact recorded on 53 steps. This identifies an obstruction to test. An intervention that clears the refrigerator is needed to attribute the remaining shortfall to that contact. [Saved trajectories and camera views](../../outputs/cabinet_closure_2026-11-29/results)

## What this tells us about prediction

At 6102, either original branch followed by the longer pull succeeds. At 6101, predicting the successful re-grasp could distinguish **a closed door from a mostly open door**, but every tested branch still failed the specified task. These two development starts therefore provide a physical mechanism and no native completion that choosing a different plan could rescue. A direct-versus-Cosmos comparison here cannot answer the project question.

The smallest useful follow-up is to replay the recovered 6101 grasp and vary only the pull posture to give the arm clearance from the refrigerator. Measure arm contact and native completion together. If a corrected pull succeeds, apply the same continuation to the keep-grip control. A sole re-seat winner would justify freezing the two plans and looking for independent starts where each can win. [Original research plan](../../docs/CABINET_FUTURE_CHOICE_PLAN_2026-11-29.md)

The six original development runs and four timing controls used the pinned DGX simulator. Every branch reproduced the original decision-state hash. Timing controls replayed the unmodified motion through the point where they diverged. [Main audit](audit.py) · [Timing audit](closure_audit.py) · [Six-run source data](../../outputs/cabinet_repair_2026-11-29/results)
