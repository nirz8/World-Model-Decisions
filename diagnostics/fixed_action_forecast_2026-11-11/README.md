# Completed fixed-action forecast/value comparison

**Extra forecast/value sampling did not improve the averaged decision rule on
this bank.** All four settings obtain6/12 successes on the same saved task
continuations, tying the original joint-value selector, always choosing the
twenty-step plan, and the observed bank ceiling. Changing forecast sampling
changes the choice at212, where both plans succeed3/3. Longer value sampling
removes a single-readout reversal at210, but averaging the cheap scores already
chooses the better plan. This is a useful sensitivity diagnosis, not a validated
scorer repair or proof that better world models cannot improve decisions.

[Frozen protocol and pre-answer correction](../../docs/FIXED_ACTION_FORECAST_COMPARISON_2026-11-11.md),
[measured results](evidence/final-report.json),
[terminal/source/input audit](evidence/terminal-audit.json),
[figure](evidence/comparison.png).

![Fixed-action comparison](evidence/comparison.png)

## What was held fixed

Eight previously executed CoffeeSetupMug action plans:standard5/twenty20 at
each of starts210–213, decision96, nominal forecast128, full32-command first
commitment and unchanged five-step/16-command continuation through native
success or600 commands. Each action has three archived continuation outcomes;
all24 outcomes are known and unchanged. No new simulator trial or visual judge.

Regenerate each proposal exactly, retaining its original raw latent. Invoke the
released future helper with1/20 denoising steps, then its value helper with1/20
steps on each **identical saved future**. Three evaluator repeats use future
seeds305–307 and value seeds405–407, separate from proposal/continuation seeds.
Fresh batch clones isolate upstream mutation. Raw values are discounted-return
outputs, not calibrated success probabilities. Each setting selects the plan
with the larger mean over its three values; exact ties choose standard5.

Every conditional call preserved the action latent exactly:144/144. Every
value call preserved future frames exactly:96/96. Both value budgets received
the same full future tensor. All152 matrix generation outputs are finite; the
eight unique regenerated proposals match stored actions, decoded RGB and value
exactly. Current conditioning matches across each plan pair. Independent NumPy
checks verify saved tensors and recompute scalar values within1e-6.

GPU containers received current observations and existing candidates only.
Actual future targets were canonically transformed in a separate CPU job, and
native outcomes joined only in private post-inference analysis. Actual endpoints
and success labels were never model inputs. The canonical processing report
verifies no CUDA initialization:flip once, official JPEG95,212 crop/224 resize;
decoded predictions are not processed twice.

## Decisions and measured utility

Plan numbers below identify their original **joint proposal** budgets. F/V are
the separately varied forecast/value budgets; candidate actions never change.

| Evaluation | Chosen at210 |211|212|213| Saved native successes |
|---|---:|---:|---:|---:|---:|
| F1,V1; mean of3 |20|5|5|20|6/12|
| F1,V20; mean of3 |20|5|5|20|6/12|
| F20,V1; mean of3 |20|5|20|20|6/12|
| F20,V20; mean of3 |20|5|20|20|6/12|
| Original joint-value rule |20|5|20|20|6/12|
| Always twenty-step plan |20|20|20|20|6/12|
| Always standard first plan |5|5|5|5|4/12|

Uniform choice averages5/12; same-bank ceiling6/12. Only210 distinguishes task
utility:standard1/3 versus twenty3/3. Both plans at211/213 fail0/3 and at212
succeed3/3. There is no headroom over always-twenty in these four inspected
starts. Primary paired utility differences are zero; the descriptive grouped
bootstrap[0,0] reflects this finite bank and is **not population equivalence**.
Three evaluator seeds and three continuations are not independent new states.

At210, single cheap value readouts select[5,20,20], under both forecast
budgets. Longer value readouts select[20,20,20] on those same futures. Across
whole origins, averaging single-readout utilities gives0.444 with V1 and0.500
with V20. The primary mean-score rule already gives0.500 with V1, so this
secondary observation supplies no primary improvement. At212, seedwise choices
remain inconsistent even with V20; longer readout is not a general stability
solution. Tiny raw margins are preserved in the JSON rather than treated as
confident probability differences.

The F20 choice at212 also selects the plan with the previously measured
22–25degree terminal tilt rather than6–8degrees for standard5. Both retain their
native-positive labels. This is a separate post-outcome quality concern at first
native completion, not a new utility, demonstrated instability or failure label.
No post-release settling test was added.

## Forecast fidelity is mixed

Compare each prediction to its own action-matched actual128 endpoint, using
repeat0 targets and all three evaluator repeats. Lower is closer to the target.

| Measured error, mean over8 plans ×3 repeats | F1 | F20 |
|---|---:|---:|
| RGB MAE /255 |0.048356|0.049521|
| RGB MSE /255² |0.013091|0.013669|
| Normalized9D robot-state MAE |0.048346|0.049011|
| Hand-position error |42.84mm|40.96mm|

F20 worsens average RGB MAE/MSE in each of the four origins. Overall9D robot
error worsens on average, with two origins improving and two worsening.
Hand-position error improves in each origin, by1.88mm on average. Thus this
intervention gives a small measured hand-position improvement without a native
utility gain, but does **not** establish uniformly better futures. Pixel error
and robot-state error do not certify task-relevant grasp/contact information.
The nominal32 horizon/end-clamped training-target limitation remains unchanged.

Future robot-state decoding uses the declared linear inverse of repeated-vector
latent injection, not an official dedicated prediction decoder. Official
injection/readback is exact after correcting the accumulator described below.
Quaternion-component MAE is not an orientation-angle or object-pose metric.

## Preserved defect, source scope and cost

The first210 worker stopped after two exact regenerations and before any
conditional future/value answers. Project-owned NumPy float32 accumulation of
1393 identical vectors introduced1.13249e-5 drift in the decoder round trip.
Float64 accumulation followed by float32 output removes the error exactly;
the1e-6 threshold is unchanged. A nonbinary-vector CPU regression test catches
the bug. The pre-answer amendment preserves source01, freeze01, failed worker
and coordinator, and allocates exactly one measurement-corrected setup rerun.
No model, sampling setting, prompt, input, outcome or semantic gate was changed.

Final cost: **154 generation calls**:10 exact proposal controls (including two
preserved controls),48 future and96 value calls;1637 configured denoising steps.
Five GPU jobs, including the failed measurement setup, consume1971.07s of the
unchanged4800s cap. CPU preprocessing6.38s; corrected coordinator1934.77s.
Peak allocated CUDA memory9,686,351,872 bytes; saved GPU artifacts118,906,955
bytes, below512MiB. Longer conditional calls average19.46s versus0.98s at1
step, excluding image decoding and other worker overhead. This is not a
matched-compute or real-time robot comparison.

All eight owned remote jobs are terminal:the preserved setup worker/coordinator
failed, and CPU plus all four corrected matrix workers/coordinator succeeded.
GPU2 is idle. All nine previous task-result hashes remain unchanged. All105
local tests pass. No new state, task rollout, weights, training or visual judge.
The read-only local watcher exited successfully after coordinator completion.

Execution source is frozen file snapshots01/02 based on private commit2ecdf7d,
with source/input SHA inventories in the evidence, not a claim that the new
files were present in that base commit. Cosmos source is pinned18a2acca; the
installed utility SHA is9cc1e4d7c8060b0d7a0479803de91123858150f652ef31c6e7c0e038ce75f003.
Conditional helper ASTs exactly match upstream; get_action has five explicit
BF16 dtype substitutions, documented by the source audit. No new upstream patch.

The [pinned RoboCasa model card](https://huggingface.co/nvidia/Cosmos-Policy-RoboCasa-Predict2-2B/blob/4b2a04c80d97202f86127ebec80461e8016ec1dc/README.md)
documents joint generation. Released helpers and dynamic training masks support
this conditional interface, but the checkpoint's exact training mixture is not
established here. Passing tensor invariants qualifies the executed interface,
not an independently trained/calibrated RoboCasa planning model. Native software
equivalence remains the existing working assumption.

## Conclusion and stopping decision

On this bank, spending more computation on the future changes a choice without
improving native success; spending more on value removes one observed
single-readout reversal without improving the averaged rule. Forecast fidelity
is mixed. The previous joint-sampling gain cannot be credited to prediction
quality on this evidence:that experiment changed actions, futures and values
together, and this isolated evaluation intervention adds no utility gain.

Do not continue tuning these settings or qualifying another generic judge on
the same four starts. The next useful research milestone is a prospectively
fixed block of independent starts, retaining all cases, with enough candidate
outcome variation to test headroom over a strong fixed proposal recipe. A
separate actual-future oracle control could then distinguish a predictor limit
from an evaluator that cannot use accurate evidence. Neither extension is
launched or allocated by this completed batch. No method/generalization claim,
automatic retry, further model calls or new collection remains active.

Raw source freezes, tensors and private outcome join remain under ignored local
and DGX outputs/fixed_action_forecast_2026-11-11. Small evidence is versioned
here; previous banks and judge qualification grades remain unchanged.
