# Can Cosmos predict the physical difference between two pushes?

**Cosmos predicted almost the same block position for different actions.** All 48 forecasts could be measured. Across the eight tight/wide starts, the typical sideways difference between the routes was 8.11 mm in the simulator and 0.23 mm in Cosmos (median absolute difference, seeds averaged per start). The median forward movement was 0.44 mm in Cosmos and 43.88 mm in the recordings, measured over matched plan samples. The reported submillimetre differences are smaller than the typical error in reading a recorded pair.

| Input to the same scoring rule | Successful choices out of 8 | What changed |
| --- | ---: | --- |
| Commanded-motion forecast | 6 | Chose tight on 4504 and 4505 |
| Frozen Cosmos forecasts | 6 | Chose wide on both, losing 4504 and rescuing 4505 |
| Compressed real images and the new shape reader | 7 | Chose tight on 4504 and wide on 4505 |
| True early poses | 7 | Selected every achievable success |

Cosmos changed four choices relative to commanded motion. Two changes had no effect on completion (both succeeded on 4500, both failed on 4506). On 4504 and 4505 the mean score advantage for wide was just 0.029 and 0.024 mm respectively. Its successful switch on 4505 came with a predicted sideways difference of −0.18 mm, while the actual difference was +8.61 mm. The saved success alone would give the wrong impression of forecast quality.

The mean error in the predicted difference between the two block poses was 12.19 mm for Cosmos, 12.24 mm for predicting identical outcomes, and 8.75 mm for commanded motion. Commanded motion had lower error than Cosmos on each of the eight starts. All 24 matched image pairs changed when the plan changed. Their small pixel differences produced little orange-block motion. Across the left and right cameras, the median shift in the orange patch was 0.035 pixel in forecasts and 6.26 pixels in real images. That second measurement uses the visible orange pixels directly and needs no 3-D pose fit.

## A difference large enough to see

The real opposite-side pushes differed by 53.4 and 59.0 mm. Across all six matched forecast pairs the magnitude of the predicted sideways difference was 0.12–0.75 mm. All six had the opposite sign, but these tiny signs are below the image reader’s typical error. Both front views also showed near-zero predicted shifts of the orange region. This localizes a problem to the action-conditioned forecast before the plan-selection score.

![Starting, recorded and forecast images for the large-motion control](large-motion-control.png)

[All eight choices and samples](results.json) · [Large-motion controls](positive-controls.json) · [Absolute block movement](displacements.json) · [Visible orange-patch movement](image-motion.json) · [Rotation differences](rotation.json) · [Pixel sensitivity](pixel-sensitivity.json) · [Main checks](audit.json)

## How much information survives the image pipeline?

We replayed recorded step-32 images through the installed Cosmos image pipeline, including the vertical flip, JPEG compression, centre crop, resize and video encoder and decoder. Both routes at each start shared the initial image and 64 follow-up commands. Every measurement used only the two front RGB views and fixed camera and block calibration. The simulator poses and final successes served as references.

The earlier reader treated the coloured dots as if they remained at a fixed height. The block can tip, and the post or hand can hide a dot. We tried triangulating the dots, then added the visible orange outline and fitted the known block shape to both cameras. We developed this reader on recorded examples and froze it before generating model forecasts. It could read 15 of 16 compressed real endpoints. On the seven readable pairs, it recovered the direction of the sideways difference on all seven. Its median error in the *difference between the two plans* was 1.26 mm. The excluded pair was 4501, where the tight route's landmark fit was inconsistent. Its recorded-view choice used the predeclared fallback for tight and selected wide.

| Start | Physical difference in sideways motion | From compressed real images | Choice from compressed real images |
| --- | ---: | ---: | --- |
| 4400, opposite-side control | −53.4 mm | −53.4 mm | Right |
| 4401, opposite-side control | −59.0 mm | −58.9 mm | Left |
| 4504, only tight finished | −5.5 mm | −5.7 mm | Tight |
| 4505, only wide finished | +8.6 mm | +6.0 mm | Wide |

The signed difference is wide minus tight in table coordinates, or right minus left for the controls. On the eight tight/wide starts, using the recorded images with the original scoring and fallback rules selected 7/8 completions. The true simulator poses also selected 7/8. The older camera measurement on the raw views selected 6/8. This is a retrospective improvement to *reading a known future*. These results reuse the eight development starts.

[Camera measurements and fit details](camera-controls.json) · [All recorded-view choices](recorded-choices.json) · [Original pilot](../same_side_push_2026-11-24/README.md)

## What the model received

The inputs were the original three cameras and robot state, the exact instruction “Push the block past the post and over the finish line.”, and one recorded 32-command plan. The frozen Cosmos Policy RoboCasa model used one shared seed-195 context per start, five denoising steps per forecast, and the same three seeds (305, 306, 307) for both plans. The forecast worker had no recorded endpoint, projection, simulator pose, or success label. The external scoring rule, camera positions and missing-image fallback were fixed. Thirty-two commands is the forecast and measurement horizon. Physical task success is assessed after all 96 commands. The four sole-winner starts can distinguish good choices from bad ones. Three other starts have two winners and one has none. An always-tight or always-wide policy succeeds on five. The commanded-motion forecast succeeds on six. Seven is the maximum.

[Protocol](protocol.md) · [Source checksums](freeze.json)

## Does the weak response also appear on a familiar task?

Both large-motion controls failed, so we ran the preidentified familiar-task check. We used all four saved CoffeeSetupMug starts 218–221, the original native task instruction, and the archived “side minus” and “side plus” plans at the same grasp decision. The checkpoint, command injection, 32-command horizon, five denoising steps and three matched sampling seeds were the same as in the push experiment. The target here was robot hand position, available directly from the simulator and the model’s robot-state output. The comparison therefore bypasses the orange-block image reader.

| Native mug start | Recorded hand-position difference | Predicted difference, three-seed mean | Direction of predicted difference |
| --- | ---: | ---: | --- |
| 218 | 12.36 mm | 2.15 mm | Agreed |
| 219 | 6.03 mm | 1.23 mm | Agreed |
| 220 | 5.61 mm | 0.57 mm | Opposed |
| 221 | 15.11 mm | 1.49 mm | Agreed |

The magnitudes are lengths of three-dimensional differences. Direction agreement means that the two vectors have a positive dot product. The earlier one-denoising-step archived forecasts showed a similarly small response. These are familiar scenes with edited action alternatives. They extend the observation to a second task and another output channel. They leave open how much of the effect comes from the checkpoint, these particular actions, or the way the inference path conditions on supplied commands.

[Five-step matched native control](native-matched.json) · [Archived one-step comparison](native-check.json) · [Original native comparison](../grasp_approaches_2026-11-12/README.md)

## What this changes for the project question

The scoring rule can use the measured early motion to select the best attainable outcomes on this bank. Frozen Cosmos supplied little of that motion, even for the large, visible control. That identifies a forecast error a future predictor would need to reduce. A claim that improving the predictor improves choices still needs a pre-action predictor that actually reduces this error and fixes more choices than it breaks on independent starts.

The next discriminating test is an action-conditioning check on one native start with a clearly observable hand movement. Compare the model’s own joint action-and-future sample, a conditional forecast given that same native action representation, and a conditional forecast given the identical decoded commands reinserted into the action slot. Trace the actual action input and mask reaching the denoiser. Reuse the recorded execution for the endpoints whenever the commands match. This separates loss due to re-encoding or the conditional inference path from a weak prediction already present in the joint sample. The earlier action-representation check had only a 1.25 mm mean physical difference between candidate plans, which makes a larger measured native control important. [Earlier representation screen](../action_encoding_2026-11-15/README.md)

The completed work used 48 primary push forecasts, 12 large-motion control forecasts and 24 familiar-task control forecasts, each in an offline reference environment. Fourteen shared joint contexts were additional calls. There were zero new simulator trials. The physical outcomes were already known and reader development used these same push starts. No learned predictor improvement or independent decision gain was tested.
