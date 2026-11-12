# Frozen grasp approach/timing comparison

**Completed and audited,12 November2026:** [Report](../diagnostics/grasp_approaches_2026-11-12/README.md).36 new trials and all96 post-evidence calls completed. All63 owned jobs terminal. More accurate actual evidence leaves choices unchanged; every plan ties in native utility within each start. The allocation is closed; no further execution or retry. The frozen methods below are preserved; this completion annotation was added after execution source27b71d5.

The12 November user authorizes different grasp approaches and timing, followed
by an action-matched predicted/actual-future choice comparison. Execute one
finite development diagnostic on the existing218–221 bank. Preserve every
earlier result. No replacement starts, automatic retries or search until a
favorable ranking case appears.

## Actions and measured outcomes

Reuse the four exact96-command prefixes, task/distribution, native checkpoint,
BF16 Torch reference and original5-step/seed195 proposals. Keep the complete
32-command first commitment and unchanged5-step/16-command continuation streams
195/196/197, native first success by600 actions. Reuse the12 completed standard
plan outcomes; four fresh baseline128 endpoint-only controls check command,
state and camera transport before any new full-task trial. These controls are
not extra task-success measurements and do not step after success.

Four deterministic plans at every start, with no object-state or outcome input:

|Plan|Frozen command rule, using zero-based32×7 source array|
|---|---|
|base|Original actions, exactly unchanged|
|late4|First four gripper commands are−1 (open); thereafter use source gripper command from four positions earlier. Six arm coordinates unchanged.|
|side_minus|Same delayed gripper; subtract0.08 from translation coordinate1 for commands0–7; all later arm commands unchanged.|
|side_plus|Same delayed gripper; add0.08 to that coordinate for commands0–7; all later arm commands unchanged.|

Four commands are0.20s at the20Hz command boundary. The lateral number is a
controller input, not a promised hand displacement. The configured OSC scaling
is0.05m per unit translation command, with native controller clipping unchanged.
We add no clipping or privileged geometric targeting. Track actual hand paths,
contacts and task outcomes privately to establish what the intervention did.
The spatial contrast is conditional on delayed closing; it is not an isolated
factorial estimate against the original plan.

Maximum36 new full-task trials:four origins ×three modified plans ×three
continuations. All slots, early successes and failures retained. Snapshot
initial/decision/128/terminal, commands and native task telemetry as before.
Require exact nonimage/proprio, physics maximum1e-10, RGB max1 with at most300
changed channels and distinct cameras for development admission. Strict camera
and native software equivalence are not newly established.

## Freeze forecasts before execution

First run one<=300s CPU-only official action injection/extraction check on all16
intended command arrays, with unchanged1e-6 roundtrip and exact untouched-frame
checks. It reads pinned helper definitions without importing/loading a model.
Finish all four preparation jobs before any new simulator trial. Exactly
regenerate each original proposal once, requiring bit-identical commands,
joint RGB and value. Clone its latent; preserve current0–4 and all original
non-action slots when constructing modified action slot5. Normalize the explicit
physical commands with the installed action statistics and inject using the
official`replace_latent_with_action_chunk`, float32 like its generated latent.
Decode with the official action extractor and unnormalizer; require residual
to the intended edit<=1e-6 and normalized absolute command<=1.5. The decoded
commands are the frozen commands actually executed, without later renormalizing
them. Base action latent and original commands remain exact. Record the small
transport residual separately; do not relax the gate if it fails.

For each of16 plans, generate three conditional futures at F1, seeds305–307,
then score each at fixed V20, seeds405–407. No action/current masking. Every
future call preserves action5 exactly and conditions on6 frames; every value
call preserves action5 and future6–9 exactly and conditions on10. Trace every
generation call and store source/input/output tensors. Save action-conditioned
latents, decoded three-camera predictions and averaged9D future robot-state
readout. No success, contacts, object poses or actual images enter preparation.
Freeze hashes of all prepared outputs before collection.

Before any conditional answer, repeat the official VAE encoding exactly and
check same-codec construction preserves encoded past0–6, action/current prefix
and the established1e-6 proprio roundtrip. Failure stops the block; no model,
precision or prompt fallback is allocated.

## Fixed scorer on predicted versus actual evidence

After collection, canonicalize each eligible repeat0 actual128 endpoint in a
separate CPU container:flip once, official JPEG95,212 crop/224 resize. Require
all four plans' nominal128 targets to include an origin in paired evidence;
keep early-success outcomes even when a nominal target is unavailable. Keep
success labels in a private analysis key outside model-readable mounts.

Three evidence conditions use the identical frozen candidate action:

1. Native F1 predicted latent/value, already sealed before execution.
2. Decode/reencode that same predicted RGB/proprio through the declared codec.
3. Actual legal128 RGB and robot proprio through exactly the same codec.

For2/3, reuse the saved current video, causal VAE encoding and official proprio
injection. Encoded past0–6 and constructed action/current0–5 must remain exact;
only future6–9 differ. Each gets the same V20 seeds405–407 used in1. The actual
future is one deterministic observed endpoint, repeated over value seeds; it
has no sampled future seed. No success labels, object state or continuation
history enter this hindsight oracle. It is an accurate observable endpoint,
not complete simulator truth, deployable input or a guaranteed optimal score.

The fixed selector chooses the largest mean raw value over its three readouts;
ties prefer base,late4,side_minus,side_plus. Evaluate that plan on all three
saved continuations, not a value-seed/continuation-seed pairing. Primary contrast
is actual-oracle minus reencoded-prediction native utility; native→reencoded
diagnoses representation effects. Report every plan/start, original-plan,
each fixed intervention, uniform and same-bank best utility, scorer margins,
seedwise choices, regret and grouped descriptive intervals. Values are
discounted-return readouts, not calibrated success probabilities.

Evaluate every eligible origin, including utility ties: the user explicitly
requests comparison of predicted and actual futures. This pre-execution design
does not reuse the previous allocation's utility-based inference gate. If all
candidate utility means tie, report that selection benefit is unidentifiable
on this bank while still measuring evidence fidelity and scorer response.
No outcome-conditioned state replacement or favorable-result early stop.
Verify decoded actual evidence's fidelity advantage with RGB
MAE/MSE, normalized9D proprio MAE and hand-position error. Source actual pixels
are true endpoint views; decoded oracle still has VAE reconstruction error.
Pixel similarity alone does not certify correct contact/utility evidence.

## Criticism and interpretation

The existing dedicated scientific critique in
`literature/PREDICTION_DECISION_EXPERIMENT_CRITIC_2026-11-02.md` applies to this
established oracle diagnostic; no new method is endorsed. Its strongest relevant
objections are retained explicitly:four previously inspected development starts,
one scene/task, uncertain conditional-model training coverage, off-policy edited
actions, short128 evidence versus600-action utility, and a scorer/interface that
may not exploit actual evidence. Hand-edited actions can create artificial
failures and cannot establish native planner competence. Baseline transport,
modest symmetric edits, all-start retention and the same-codec bridge constrain
these objections; they do not remove them. No fresh generalization claim.

An oracle gain with measured fidelity improvement establishes an opportunity
for better evidence under this scorer. It does not show a learned predictor
upgrade. No oracle gain despite headroom leaves scorer, horizon, hidden-state
and off-policy limitations unresolved; it cannot prove useful information is
absent. Terminal tilt/contact/lift remain diagnostics, not changed task labels.
A future learned-method claim requires separate attainable-predictor evidence
and independent confirmation. Do not repeat this allocation to force a signal.

## Bounds and closure

Four preparation jobs at<=900s:4 exact regenerations+48 F1 futures+48 V20 scores
=100 calls. Twelve continuation model jobs<=1800s,<=90 requests each:<=1080
calls. Four post jobs<=900s:96 V20 scores. **Maximum1276 generation
calls and28800 model-GPU job seconds.** Forty simulator jobs<=700s (four controls,
36 new trials); collection deadline14400s, CPU preflight300s/preprocessing300s, outer
coordinator23400s, compressed references4GiB, prepared/evidence artifacts1GiB.

Only freshly idle locked permitted GPUs1(simulator)/2(model). Excluded GPU0 is
untouched. Installed isolated Singularity runtimes; no downloads, host changes,
training, physical actuation, visual judges, replacement states or automatic
retries. Stop on integrity/numerical/limit failures, retaining all partial data.
Close with independent source-array/trace/state/input/tensor/provenance/hash/job
audits, all earlier result hashes preserved, idle-machine snapshot, small report
and synchronized project entrypoints. Raw runs stay private/ignored; no push.
