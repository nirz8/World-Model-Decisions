# Fixed actions, crossed future and value sampling

The user explicitly requests running the comparison in goal-pursuit mode toward
a clear conclusion. The active goal concerns whether changing forecast/value
evaluation with candidate actions held fixed changes ranking and measured task
success. This finite existing-data test supersedes earlier no-new-inference
notes for this allocation only. No simulator trials, training or new states.

## Question, power and source contract

Use the eight already executed CoffeeSetupMug plans:5/20-step joint proposals at
each of210–213. Each has three frozen continuation outcomes. Their actions and
utility labels remain immutable. Only210 distinguishes plan utility:1/3 versus
3/3;211/213 both0/3;212 both3/3. Always choosing the20-step plan already obtains
the observed bank ceiling6/12. We cannot demonstrate gain beyond that ceiling;
we can test whether a changed evaluator preserves or loses the available gain
over the4/12 standard first-plan baseline. Do not expand cases after results.

Pinned Cosmos source18a2accadf4e7a3531e56754102af5a24d2316da exposes
get_future_state_prediction conditioned on a generated action latent, then
get_value_prediction conditioned on the resulting future. get_action returns
the raw generated latent and original clean latent; its image decoder receives
a clone, preserving the action latent. The available RoboCasa model card
documents parallel joint generation. A separately qualified RoboCasa planning
checkpoint is not supplied by this test. The generic training code has special
rollout masks for future/value conditioning; the actual released checkpoint's
training mixture is not established by those code paths alone. Treat this as a
controlled released-helper intervention on the installed checkpoint, not proof
of a trained/calibrated standalone planner or a universally valid conditional.

Inference uses the existing pinned BF16/eager Torch reference and same weights.
Runtime must have min_conditional_frames5, state_t11, value input masking false.
RoboCasa latent slots:current0–4, action5, future proprio6, future wrist/left/right
7–9, value10. Future inference conditions on0–5; value inference on0–9. The
sampler's clean-output pass and denoiser's conditional-frame replacement support
exact prefix checks. No upstream source edit, numerical correction, prefix
replacement, clipping of predicted proprio or alternative checkpoint is used.

## Frozen comparison and structural gate

For each origin, first regenerate both existing plans with their original
joint step budget and seed195, retaining the raw return this time. Require
exact action arrays, decoded images and scalar value equality with the stored
bundles, and matching current conditioning across the pair. Then freeze those
action latents. No new action is executed or substituted into an old rollout.

Cross future-step budgets1/20 with value-step budgets1/20. For each plan, sample
three futures per future budget using seeds305/306/307. Evaluate each exact
future twice, with value budgets1/20 and seeds405/406/407 respectively matched
by evaluator-repeat index. These evaluator seeds differ from action and task
continuation seeds. Fresh recursive clones isolate each mutable data_batch.
No ensembles are hidden inside helper calls. Save every future once and reuse
it across the two value budgets, holding future evidence fixed for that contrast.

Record every actual model.generate_samples_from_batch call and its effective
conditioning count. Require finite tensors, unchanged source tensors, bit-exact
action frame5 through all future/value calls, and bit-exact future frames6–9
through value calls. Current legal observations and their hashes stay fixed.
The first origin's structural checks gate subsequent origins; an unfavorable
semantic ranking never stops or replaces a case. Any failed invariant, numeric,
input/source or memory check preserves partial evidence and stops without an
automatic profile/model/prompt retry. Passing is runtime/interface evidence,
not native-equivalence or research-generalization qualification.

## Independent targets and evaluation

Inference mounts contain only whitelisted current legal bundles, existing
candidates, code/config and public model assets. No actual future or outcome
labels enter the model process. A separate CPU preprocessing job applies the
previously audited pinned canonical transforms to the eight actual128 repeat0
targets:one flip, official JPEG95,212 center crop/224 resize. Predictions are
already in decoded geometry and are not transformed again. Separate private
grading joins the same existing native-success labels only after outputs freeze.

For each(F,V) cell, choose between the two actions by mean raw value over the
three evaluator seeds, ties standard5. Compute utility from all three saved
continuation outcomes of the chosen plan, then average whole origins. Also
report per-evaluator-seed selections, margins, seed agreement, first/always20/
uniform/joint-value baselines, and same-bank ceiling. Do not pair evaluator
repeat r with continuation r or count96 scores as96 independent task trials.
Values are not calibrated probabilities. Preserve unknown/invalid output;
no inference of failure from missing data. One informative origin is the main
limitation and cannot support population ranking accuracy.

Supporting forecast measures are RGB MAE/MSE in the common canonical image
domain, normalized9D robot-proprio MAE and end-effector position error. Read
future proprio by averaging complete repeated9-vector blocks in latent slot6,
the linear inverse of the released tiling injection. Validate that construction
on injected known proprio with<=1e-6 normalized error before using it. This is
a declared measurement construction, not a new official decoder or object-state
predictor. Robot-state/RGB fidelity does not certify task-relevant future
information, contact mechanics, completed success, uprightness or stability.

Compare F1/F20 at fixed V and V1/V20 on identical frozen future tensors. If
forecast fidelity improves while selected utility does not, report the measured
disconnect for this intervention and bank. If only V changes choices, locate
sensitivity in the readout sampling. If no choice changes, conclude that the
tested rescoring does not alter decisions here. If AR loses the joint baseline,
report that interface effect; the finite value probe cannot prove missing
predictive information. Mixed fidelity metrics are not called a uniformly
better forecast. No clear-conclusion requirement forces a positive finding.

## Bounds and criticism before implementation

Eight exact regenerations +48 future calls +96 value calls =152 generation
calls. Four sequential single-GPU jobs,<=1200s each and4800s total, only freshly
idle locked permitted GPU2. One CPU preprocessing job<=300s, coordinator<=5400s,
raw output<=512MiB. Keep GPU0 excluded, no reset/FP32, host changes, downloads
of weights, new model, training, physical actuation, new rollouts or visual judge.
One pinned public model-card read is source auditing, not a weights allocation.

Strongest objections:only one case can change measured utility; these are
inspected development cases with archived outcomes; AR masks can introduce a
checkpoint/interface distribution shift; mean score aggregation and numerical
sampling cost can matter; low-level fidelity is not the physical objective.
The fixed factors, shared-noise seeds, explicit checks and preserved simple
baselines bound interpretation. The imported scientific critique applies;
no independent new critic or novel method endorsement is claimed. Keep the
previous212 tilt concern separate from native utility and do not relabel it.

A conclusion concerns this fixed bank, checkpoint and released-helper
intervention. Generalization and isolated improvements to a learned predictor
remain separate questions even if the intervention changes choices.

## Preserved setup defect and pre-answer arithmetic correction

The initial210 job stopped after two exact proposal regenerations, before
any future/value conditional calls. A float32 NumPy accumulator averaged1393
identical repeated robot-state vectors with1.13249e-5 drift, exceeding the
unchanged1e-6 round-trip threshold. A nonbinary CPU reproduction shows the same
accumulation error; float64 accumulation followed by float32 output returns
the injected vector exactly. This corrects project-owned measurement arithmetic,
not model inference, sampling, prompts, thresholds or stored outcomes.

Preserve source01/freeze.json/e210 and its failed job/coordinator. Freeze source02
with only this measurement correction and explicit resume bookkeeping. One210
setup rerun adds two controls:10 regenerations+48 futures+96 values=154 calls.
The four-cell matrix/seeds/data/selection rule remain unchanged. Count the failed
70.2602s GPU job against the same4800s cap and reduce the new210 timeout to1129s.
Reuse successful CPU preprocessing. No profile, model or semantic retry/sweep is
authorized. Stop on any further structural failure. This amendment is recorded
before the first conditional future or value answer.
