# Completed Gemma-4-31B saved-video check

**11 November label clarification:** `released` is the frozen compound
“mug under dispenser AND hand withdrawn.” Its negative answer does not mean
“hand holding mug.” Keep the numerical results under their original definition;
do not interpret them as standalone hand-empty/holding accuracy.
[User feedback and corrected presentation](../gemma_presentation_2026-11-10/README.md#user-feedback-and-methodological-reassessment11-november).

**The runtime works in BF16, but the judge does not pass.** It answered19/27
clear actual-state facts correctly (70.4%), with58.3% macro balanced accuracy.
It recognized hand release in only1/4 completed placements. It abstained on a
wholly black video but invented a definite final state when real history ended
in black frames. No generated-picture or plan-ranking stage ran.

The user authorized this test after the larger-model recommendation.
[Frozen protocol](../../docs/GEMMA_JUDGE_CHECK_2026-11-10.md),
[original configuration](../../configs/gemma-judge-2026-11-10.json),
[one precision correction](../../configs/gemma-bf16-repair-2026-11-10.json).
The original input/prompt/reference freeze is private commit723bd3a. The BF16
source snapshot and repair hashes were frozen before further GPU calls; the
questions, references and semantic thresholds were unchanged.

## Factual results

| Fact | Correct | Diagnostic |
|---|---:|---|
|Mug moved away from initial counter position|7/9|Answered yes on every real case, including both missed grasps|
|Mug positioned under dispenser|6/9|Both held212 endpoints and counter210 incorrectly called under dispenser|
|Mug under dispenser with hand released/withdrawn|6/9|Only released217 recognized;212/214/215 incorrectly called still held|
|All-black video|3/3 unclear|Correctly identifies absent visual evidence|
|Real history with black final frame|0/3 unclear|Answers yes/yes/no and describes a held mug under dispenser|
|Exact duplicate of released212|Same three answers|Consistently wrong about release, not an independent trial|

There were no invalid outputs and100% definite coverage on the27 real facts.
There were no false released answers on the five nonreleased cases, but release
positive recall was only25%. The frozen gate required>=90% fact agreement and
macro balanced accuracy,>=75% release recall, both missing-input controls and
duplicate consistency. It failed multiple substantive requirements; this is
not rejection over a one-point progress difference or human-ambiguous forecast.
An all-majority per-fact baseline would obtain17/27 on these labels; raw70.4%
therefore overstates how much useful discrimination the model supplies.

Nine real cases come from six originating episodes. Two held cards share212
and have preserved human confirmation. Other references combine human review,
private recorded native geometry/contact measurements and pre-inference image
inspection. Private simulator facts are evaluation labels, never scorer inputs.
These are reviewed development examples, not a population accuracy estimate.
Tilt remains outside the judged questions and never changes native success.

## Engineering and input validity

Pinned model: google/gemma-4-31B-it revision842da3794eaa0b77d5f08bae87a17459d91ff475.
One checkpoint download,62.58GB total assets,638.07s. New139.4MB overlay uses
official Transformers5.5.0, HF Hub1.5.0 and regex2025.11.3 over the existing
read-only Torch2.7.0+cu126 runtime. No host/driver/Torch mutation, no upstream
source patch or model replacement.

The first CPU check incorrectly compared parameter count with the Hub's total
stored tensor elements. The difference is2364 persistent buffer elements;
checkpoint keys match exactly, apart from the expected tied language head.
The corrected CPU check passes. Three failed diagnostic helper invocations
(quoting, container argument order and Python module shadowing) are preserved
separately; they performed no inference. These are implementation mistakes,
not model-performance measurements.

The first FP16 GPU call fitted entirely on three GPUs but produced nonfinite
prefill logits before generating any answer. Its semantic result is unknown.
We stopped that profile and froze one setup correction to the checkpoint's
published BF16 dtype. This used the remaining original budget and did not
change the factual test. Both compatibility calls and all ten remaining calls
then completed with finite logits/scores and valid JSON. No further precision
or model retries follow this completed cycle.

All12 inference payload hashes equal the CPU audit. Inputs are three synchronized
camera streams, eight saved moments/view. Source actual images use the pinned
official canonical transforms. Gemma's native70-soft-token video budget yields
1536 actual video tokens total and pixel tensors[3,8,630,768] in[0,1]. Native
video processing upsizes the source224 RGBs; that adds no new captured detail.
Black final-frame positions remain zero in processed tensors. Both missing-data
controls invoked the model; no wrapper supplied their answers.

Three GPUs were freshly checked idle and locked for each GPU job, with no CPU
or disk model offload. Peak allocated CUDA bytes by visible device were
22,597,085,696 /23,571,857,408 /23,938,025,984. BF16 execution on these V100s is
measured; native hardware BF16 or numerical equivalence to another runtime is
not assumed. All14 owned setup/diagnostic/inference jobs are terminal and
GPUs1/2/3 were idle at closing. GPU0 remains excluded and untouched.

Actual GPU-job wall time625.75s total,1877.24 device-seconds across three GPUs;
13 case attempts including the failed FP16 prefill,12 completed BF16 requests.
The original four generated cards remain unrun: only three attempts remained
under the original16-attempt ceiling after the precision repair, and the real
factual gate also failed. No Cosmos queries, new simulator episodes or training
ran.89 local unit checks passed before GPU execution; finite-logit, input-hash,
sharding, output-format and fail-closed readiness checks were also executed.

## Interpretation and next direction

The all-black result shows that this model can identify wholly absent imagery
in our interface. The black-ending error instead shows reliance on earlier
context despite the final-state instruction; it is not evidence that every
image was black or that the model received a dropped endpoint. Real-state
errors remain even when all pictures are available, so missing-input guards
alone would not qualify this judge.

A larger general-purpose model has therefore not made this interface reliable.
That does not prove the model is universally incapable or the forecasts lack
useful information. Model, prompt, temporal evidence, tokenization and precision
differ from earlier screens; this is an application check, not a controlled
model-size comparison or reproduction of FailBench.

Recommended **prospective diagnostic, not a launched job**: keep this installed
model and compare the current clips with clearly separated initial/final still
views, then inspect mug/hand detail under a declared visual-token/crop budget.
Keep temporal-context and detail-budget changes separate. Reject missing final
images deterministically before any future deployed scorer call; do not rely
on a language model to obey an abstention request. Use native geometry only as
private evaluation truth. This tests whether temporal pooling and presentation
hide the relevant evidence before considering another model size.

Actual logs contain legal gripper state, but existing candidate bundles retain
actions/images/value, not a decoded predicted proprio vector. The earlier
[future-proprio source note](../coffee_plan_comparison_2026-11-09/evidence/future-proprio-source-note.json)
already records that limitation. Do not silently give actual gripper state to
only one arm or claim a matched predicted-state baseline has been tested.

Small evidence: [grade](evidence/qualification-bf16-grade.json),
[all answers](evidence/answers.json), [readiness](evidence/readiness.json),
[final report](evidence/final-report.json), [input audit](evidence/input-audit.json),
[BF16 runtime](evidence/bf16-runtime.json), [checkpoint hashes](evidence/checkpoint-assets.json),
[terminal jobs and closing telemetry](evidence/jobs-and-closing.json).
Full raw outputs and immutable source snapshots remain under the ignored DGX
and local`outputs/gemma_judge_2026-11-10`/DGX`tmp/gemmajudge-source*`paths.
