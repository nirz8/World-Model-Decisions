# Why the recorded future favors the missed grasp in case 210

The three recorded camera views drove the reversal in Cosmos’s conditional score. Supplying those views was sufficient to make grasp 197 win with either source of robot-state readings. Supplying the recorded robot state alone slightly strengthened the preference for grasp 195. Each of the three scoring repeats gave the same winner in every condition. [Scores by plan and repeat](results.json)

Grasp 195 picked up the mug in all three saved continuations and finished the full task once. Grasps 196 and 197 missed the pickup and finished zero times. We evaluated the same three candidates at the same starting observation. The future evidence came from the end of their 32 commands. Each prediction and recording had already passed through the same encoder in the [previous comparison](../wrong_choice_2026-11-22/README.md).

| Future camera views | Future robot state | Highest-scoring grasp | Mean score gap, 197 minus 195 |
| --- | --- | --- | ---: |
| Predicted | Predicted | 195, pickup | −0.000764 |
| Recorded | Predicted | 197, miss | +0.003479 |
| Predicted | Recorded | 195, pickup | −0.001051 |
| Recorded | Recorded | 197, miss | +0.003045 |

With robot state fixed, changing the cameras increased the miss’s score relative to the pickup by 0.004243 with predicted state and 0.004096 with recorded state. With images fixed, changing the state reduced that gap by 0.000287 or 0.000435, respectively. The interaction between those changes was −0.000147. The original ranking flipped even though both grasps’ absolute scores dropped when the recorded images replaced the predictions. These numbers measure differences on the model’s value scale.

## Does the preference follow a particular grasp’s recorded images?

In a second check we exchanged observations between 195 and 197. Each grasp kept its own action and current situation. Grasp 196 retained its own recorded future and stayed in the competition.

| Recorded inputs exchanged between 195 and 197 | Winner among all three | Mean score gap, 197 minus 195 |
| --- | --- | ---: |
| Neither | 197 | +0.003045 |
| Camera views only | 195 | −0.006324 |
| Robot state only | 197 | +0.003620 |
| Camera views and robot state | 195 | −0.005731 |

The winner followed the views from the missed grasp even when we attached those views to the pickup action. The robot readings contained a visible physical distinction of their own. The recorded finger-joint separation was 15.8 mm for 195 and 2.1 mm for 197. All nine robot coordinates moved together in this test, so the measured state effect cannot be assigned to finger separation alone.

The intervention identifies a camera-dependent score reversal for this saved decision. The three cameras changed together, and the learned score can depend on how the view fits the action. Which view, object, contact cue, or other image feature contributed remains open. The mixed inputs are diagnostic counterfactuals, and the three seeds measure repeatability at one starting state.

All 54 conditional scores completed. An independent reconstruction checked every input against its named source and verified the preserved frames and scalar readout. All 18 anchor outputs reproduced the earlier complete output exactly. The experiment used saved observations and fixed commands throughout. New task collection is paused. [Protocol](protocol.md) · [Analysis](analyze.py)
