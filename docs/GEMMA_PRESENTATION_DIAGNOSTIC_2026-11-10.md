# Same-model presentation diagnostic

10 November2026. The user said **"Ok, do that"** after the recommendation
to separate final pictures from history, inspect visual detail with the same
installed model, and guard missing final pictures. This supersedes the previous
no-automatic-retries statement only for this prospectively frozen diagnostic.

## Question and design

Does changing temporal presentation or the processor's spatial budget help
the installed pinned Gemma-4-31B judge distinguish missed grasps, holding and
release? Reuse five reviewed actual cases: counter210, counter211, held212-195,
released212 and released217. These include two failed counter cases, one held
case, one previously missed release and one previously recognized release.
They are development examples from only four origins, not held-out validation.

Cross two factors: eight-frame synchronized clips versus explicitly labelled
INITIAL and FINAL still views, and70 versus280 maximum soft tokens per image
or video frame. The five video70 baseline answers already exist and are reused
without inference. Run exactly15 new requests: video280, stills70 and stills280
for each case, in that order per case. Freeze this complete panel before any
answer is seen; do not choose the next condition based on a case's result.

Use the same canonical224 RGBs, three cameras, factual definitions, greedy
decoding,256 output-token cap, BF16/eager runtime and model revision
842da3794eaa0b77d5f08bae87a17459d91ff475. Only the still prompt's media-description
paragraph and explicit INITIAL/FINAL image labels change. The three fact
questions and yes/no/unclear definitions remain byte-identical. No adaptive
object crop, simulator coordinates, privileged state or labels enter inputs.
Increasing the full-view spatial budget gives mug/hand details more processed
pixels but adds no new captured information beyond the224 source. Stills contain
six images; clips contain24 frames. Thus video/still effects combine temporal
context removal, media representation, labelling and total-token changes;
they cannot establish a specific internal temporal-pooling mechanism. Low/high
comparisons within either representation isolate the configured detail budget.

## Missing-image guard and input audit

Before processing or inference, require three readable224 RGB final images
with matching source hashes. Any missing final view or exact all-zero final
view returns all three facts as unclear without invoking the model. Corrupt,
wrong-size or hash-mismatched images are invalid inputs, never model judgments.
This conservative exact-black/missing guard is wrapper behavior, not learned
abstention, and does not detect every possible damaged/dark image.
Exercise whole-black, real-history/black-final and one-missing-final controls
on CPU; they consume zero model requests. Audit all15 complete payloads on CPU,
including image order, actual token/patch counts, tensor hashes, finite pixels
and source checksums. Require identical CPU/GPU tensor hashes before inference.
Preserve independent source provenance and unchanged private references outside
the inference container. No new labels or reason-text matching.

## Budget, analysis and stop rule

One CPU job<=300s, one GPU job<=1800s on freshly idle locked GPUs1/2/3,
<=5400 device-seconds,15 model calls maximum, no downloads. Retain known BF16
profile; no FP16 retry, CPU/disk offload or model/runtime sweep. Source/prompt/
pack hashes must be frozen before inference. Network disabled, source/env/model/
public pack read-only, private keys not mounted. Stop on numerical, memory,
availability, input-audit or timeout errors; preserve partial results without
automatic repair. All results count; no extra cases or generated-picture runs.

Report each of four conditions on the same15 real facts: accuracy, coverage,
per-fact positive/negative recall and individual answers, plus paired changes
from old video70 and low-to-high within each representation. A missing/unclear
or invalid answer is not counted correct for a clear factual reference.
Retain all failures. Report guard pass separately. No condition qualifies a judge
or forecast/utility scorer on this small inspected development panel; readiness
remains false even if every fact becomes correct. A positive result would justify
one separately frozen unseen-case check, not immediate deployment or ranking.

Strongest objection: we have repeatedly tested these examples and can overfit
the interface. A fixed small factorial diagnostic can localize an actionable
presentation problem, but cannot estimate generalization or prove useful
forecast/actual comparison. No method is being endorsed. Prior failure evidence,
the nine-case original grade, native task utility and all completed banks remain
unchanged. No simulator/Cosmos jobs, training or new candidate collection.

## CPU routing correction before any model inference

Audit01 completed without CUDA but emitted a missing-fps warning. Code inspection
found that Transformers ignores flat modality arguments when an explicit nested
modality kwargs dictionary is supplied. Our new high-detail wrapper passed
video_metadata flat alongside nested videos_kwargs; the old completed video70
baseline used flat arguments consistently and its timestamp audit passed.
Invalidate audit01 for inference. Preserve it, and freeze one audit02 with
video_metadata inside videos_kwargs plus explicit decoded timestamp and still
label-order assertions. Copy source RGBs to writable arrays to remove the
read-only-array warning. Same images, prompts, questions, cases and GPU budget;
no model call occurred. CPU ceiling becomes two300s jobs (600s total). Freeze02
references freeze01; no other repair or semantic retuning follows automatically.

## Memory failure and completion of unaffected frozen still conditions

The first video280 prefill exceeded memory in eager attention's FP32 softmax
before generating an answer (attempt01,26.84s). All three GPUs returned idle.
Preserve this as an unmeasured semantic condition, not a wrong factual answer;
do not retry it, change attention/precision/sharding, or run the other four
video280 cases. The original stop rule would also discard the two independently
frozen still conditions. To finish the user's authorized presentation test,
amend that self-imposed scheduling rule before seeing any new model answer:
execute only those ten unchanged still payloads in one bounded successor job.
No new condition, cases, prompt, thresholds, model or payload is introduced.

The still70/still280 budgets are384/1536 actual visual tokens per request,
versus6144 for video280. Freeze03 permits only these ten payloads, requires the
preserved OOM and unchanged audit02 tensor hashes, and counts the failed first
attempt:<=11 total calls,<=1800 GPU-job seconds across both jobs (successor
<=1730s),<=5400 device-seconds. No further successor, repair or retry is allocated.
This is an explicitly recorded deviation from the original all-condition stop
rule, not a successful four-cell factorial experiment. Video70/still70/still280
can still answer the authorized presentation question; the missing video280 cell
prevents estimating a presentation-by-detail interaction.

Reporting correction at closure: the five frozen cases span four origins
(210,211,212,217), not the three stated in the original prose. Case identities,
labels and tensors were unchanged; immutable execution snapshots preserve that
prose error. See the completed diagnostic report for measured results.
