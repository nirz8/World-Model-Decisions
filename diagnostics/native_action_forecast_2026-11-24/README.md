# Does Cosmos lose the motion when we feed its own action back?

On one recorded mug reach, the first large hand-position error was already present when Cosmos generated the action and its future together. Feeding its own action back reduced the endpoint error from **108.5 to 99.5 mm** at the same sampling seed. Rebuilding the action from the exact executed commands gave **99.1 mm**. On eight previously recorded push decisions, correcting the part of the forecast shared by both routes sharply improved position accuracy and cost one completion. Correcting the shared motion and the difference between the routes together reached every available success.

## The same native action, three ways to forecast

At CoffeeSetupMug start 218 the robot executed all 32 original commands from step 96 to step 128. Its hand moved **115.8 mm**. This was the first of the four familiar mug starts previously tested and had a clearly recorded motion. The fixed five-step, seed-195 joint forecast reproduced its archived action, entire latent output and three camera images exactly. The conditional forecasts received only the original starting input and the action. All 224 decoded command numbers matched the recorded execution bit for bit.

| Forecast, seed 195 | Predicted movement length | Movement along the recorded direction | Distance from recorded endpoint |
| --- | ---: | ---: | ---: |
| Hand stays at its starting position | 0 mm | 0 mm | 115.8 mm |
| Action and future generated together | 69.5 mm | 27.9 mm | 108.5 mm |
| Original internal action fed back | 88.9 mm | 49.3 mm | 99.5 mm |
| Executed commands fed back | 88.1 mm | 49.0 mm | 99.1 mm |

Direction accounts for much of the error. Along the simulator's X axis, the hand actually moved **+22.8 mm**. The joint forecast predicted **−56.8 mm** and the two feedback forecasts predicted **−62.6 and −61.9 mm**. The same hand-position measurement recovered the stored actual endpoint to within 4.4 mm when given its encoded robot state. The forecast errors above refer to the model's robot-state output. Overall image error also fell slightly, from 0.056 to 0.053 mean absolute RGB error on a 0–1 scale. An image-wide average cannot establish the grasp outcome.

![Initial views, recorded endpoint and same-seed Cosmos forecasts](camera-comparison.png)

For seeds 195, 305, 306 and 307, changing from the original action representation to the reconstructed commands shifted the predicted hand endpoint by **0.65–1.54 mm**. All four conditional forecasts using the original representation had less endpoint error than the one archived joint forecast, with errors from 98.1 through 104.7 mm. The three additional samples vary conditional sampling noise for this exact action. They do not add new physical decisions.

The action mask was off in all five joint network evaluations, as expected when generating an action. In all 40 conditional network evaluations it was on, and the action input matched its expected value exactly after the model's scale and precision conversion. The input action tensors for the two representations were distinguishable. Corresponding first evaluations used the same current input and future noise. This establishes that supplying the action worked at the network boundary. It leaves open how much the trained network uses that input internally. The first attempt reproduced the joint forecast and stopped when a command-rounding check failed. Before making any conditional forecasts, we corrected rounding in the command-only representation and verified that its network input was identical to a uniform tile at the model's precision. The completed run comprised one joint and eight conditional forecasts. The stopped attempt contributed one technical joint replay.

[Frozen comparison and rounding note](protocol.md) · [All errors and trace checks](results.json) · [Executed-command provenance](provenance.json) · [Network trace](../../outputs/native_action_forecast_2026-11-24/check02/trace.json)

## Does the specific directional error recur?

An archive-only check recovered the other three original joint forecasts and verified the 32 actual commands at every start. Their endpoint errors were 55.2, 34.4 and 43.4 mm at 219, 220 and 221. Their signed X errors were +8.2, −0.3 and −1.2 mm, compared with −79.6 mm at 218. A fixed change of X sign or offset is poorly motivated by these examples. The joint forecast underestimated the upward movement on all four. These recorded reaches came from the same task and phase. [Per-axis results](archived-joint.json)

## Which forecast correction changes a choice?

We reused the eight tight/wide paired push starts, all 48 readable Cosmos forecasts and their already recorded outcomes. For each matched sampling seed we split the predicted block pose into the two plans' mean centre and heading, and the wide-minus-tight displacement and rotation. We substituted each component from the true step-32 poses, then scored the reconstructed poses with the same initial camera estimate of the post, geometric scorer, seed averaging and tie rule. This is a retrospective diagnostic. The substitutions use simulator information that a chooser would have to predict before acting.

| Step-32 pose components supplied | Mean landmark error | Successful choices | Change from raw Cosmos |
| --- | ---: | ---: | --- |
| Cosmos for both components | 52.8 mm | 6/8 | Baseline |
| Recorded shared pose, predicted difference | 6.0 mm | 5/8 | Lost 4505 |
| Predicted shared pose, recorded difference | 52.5 mm | 5/8 | Lost 4507 |
| Recorded shared pose and recorded difference | 0 mm | 7/8 | Rescued 4504 and retained every prior success |

The error averages the distances of the two end landmarks across plans, seeds and starts. It measures absolute endpoint accuracy. Three starts had two successful routes and one had none. Only four decisions could distinguish the selectors. At 4504 only tight succeeded. Each partial correction still chose wide there. Correcting both chose tight. At 4505 the shared-pose correction alone switched away from a successful wide route. The scoring rule evaluates the block relative to the post, finish line and lane edge. Both where the block is and how far apart the routes are can affect which constraint determines the ranking. Reconstructing both original components reproduces every archived raw score, and reconstructing both true components reproduces the simulator landmarks.

[Per-start choices, margins and all substitutions](paired-choices.json) · [Original paired push forecasts](../cosmos_push_2026-11-24/README.md)

## Implication for the research question

The measured representation change produced too small a difference to explain the large endpoint error at 218. A separate result connects accuracy to choice: on the eight push starts, improving mean endpoint accuracy from 52.8 to 6.0 mm made selection worse. An attainable pre-action predictor must supply accuracy in the parts of the physical scene and route difference that determine the ranking. The next comparison should estimate both shared block motion and action-dependent displacement from the starting observations and commands, then test against raw Cosmos, commanded motion and a direct chooser on independent starts with room for choices to improve. Freeze the scorer and count decisions fixed and broken. The current development bank establishes a potential gain of one over the command baseline. All physical evidence in this diagnostic came from saved executions.
