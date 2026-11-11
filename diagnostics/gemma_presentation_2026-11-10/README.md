# Gemma presentation diagnostic: useful detail, still an unreliable judge

Completed11 November2026 Israel time (10 November UTC). **Detailed stills improve
this five-case development panel from10/15 to12/15 correct facts, but do not
qualify the judge.** Location under the dispenser becomes correct on all five
cases; both failed-grasp cases are still called moved, and one of two releases
is still missed. No future-picture or plan-ranking evaluation ran.

[Protocol and recorded amendments](../../docs/GEMMA_PRESENTATION_DIAGNOSTIC_2026-11-10.md),
[paired analysis](evidence/analysis.json),
[pictures and all answers](../../outputs/gemma_presentation_2026-11-10/comparison.html).
That page is an inspection artifact, not a new human labeling task.

## Same five cases, same factual questions

| Input | Correct facts | Macro balanced accuracy | Actual releases recognized |
|---|---:|---:|---:|
|Previous eight-frame video70, reused|10/15|63.9%|1/2|
|Separate initial/final stills70|10/15|63.9%|0/2|
|Separate initial/final stills280|12/15|75.0%|1/2|
|Video280|Unmeasured: first prefill exceeded memory|Unknown|Unknown|

All completed answers were definite, valid JSON. Coverage100% does not mean
reliability. The panel contains counter210, counter211, held212-195, released212
and released217, from **four origins**. They were selected from already reviewed
examples, with preserved references. This is development diagnosis, not an
unseen-case performance estimate. The original nine-case grade remains failed.

At higher still detail, under-dispenser judgments improve from3/5 to5/5.
The moved-negative recall remains0/2. Release212 is fixed, but release217 changes
from correct in the clip to wrong in both still conditions. Stills70 fixes
counter211 movement; increasing detail makes it wrong again. Relative to
video70, stills280 fixes three facts and breaks one. Relative to stills70,
stills280 also fixes three and breaks one. Gains are specific and nonmonotonic.
No false released positives occurred in the three nonreleased examples.

Thus visual presentation affects the answers, and extra detail can help spatial
relations. Neither removing history nor increasing detail reliably resolves
object identity or hand contact. These results cannot establish an internal
pooling mechanism: still/video changes also change temporal context, modality,
labels and total tokens. The missing video280 cell prevents estimating the
full factorial interaction. Native utility, including the separate tilt issue,
was not changed or replaced with a progress label.

## Guard, input integrity and preserved engineering failures

A deterministic wrapper returns all unclear if **any** final camera is absent
or exactly black. Whole-black, real-history/black-final and one-missing-final
controls all pass on CPU, invoking no model. Corrupt/checksum-mismatched/wrong-size
images are invalid inputs. This is wrapper behavior, not learned abstention;
it does not detect every damaged or poorly exposed picture. It cannot fix
wrong answers on intact pictures.

The first CPU audit finished but warned that video fps was absent. Our new
wrapper mixed flat metadata with nested detail kwargs; Transformers ignored
the flat metadata. Preserve audit01 as invalid for inference. Before any model
call, freeze02 moved metadata inside videos_kwargs and added exact timestamp
and still-label-order checks. Audit02 passes all15 payloads without CUDA. The
previous video70 baseline's independently checked timestamps remain correct.
This was our new diagnostic-wrapper mistake, not a model-performance result.

The video280 input has6144 visual tokens (6640 total), compared with384/1536
visual tokens for stills70/stills280 (702/1854 total). Its first eager-attention
prefill tried to allocate another9.09GiB on a32GiB device and failed before
an answer or a finite-logit measurement. There was no precision/attention/
sharding change or retry; the other four high-detail clips stayed unrun.

An explicit pre-answer amendment to the original all-condition stop rule then
completed only the ten **already frozen** still payloads. Freeze03 requires the
preserved OOM and passing audit02, counts that first failed attempt and keeps
the original total budget. This scheduling deviation is recorded prospectively;
no cases, prompts, facts or tensor payloads were tuned after seeing answers.
All ten GPU payload hashes exactly match CPU audit02; all ten prefill and
generation numerical checks pass in the unchanged pinned BF16/eager runtime.
Canonical224 pictures were reused, with no adaptive crops, new captured detail
or privileged model inputs. Private references were not mounted in inference.

## Closing record and next decision

Eleven new case attempts: one failed clip prefill and ten completed still calls;
five old clip answers reused. Four terminal jobs, GPU-job wall time378.70s
(1136.10 device-seconds), CPU jobs38.77s. GPUs1/2/3 idle at closing; excluded GPU0
untouched. No new weights, simulator episodes, Cosmos calls or training.
Nine focused local unit checks pass, including missing/black/earlier-black/
corrupt-image handling and byte-identical factual questions. Exact payload,
numerics, sharding, budget and closing checks also pass. Input availability
and runtime passage do not establish factual or forecast reliability.

Readiness remains false for actual facts, generated futures and plan utility.
No further job or model/prompt sweep is allocated. Before another broad judging
cycle, a useful narrower diagnostic would ask whether the model can correctly
locate the mug and gripper, then classify their relation on unseen saved cases.
This is a proposed diagnostic, not an endorsed method or evidence it will work;
more direct task-specific visual measurement remains an alternative. Current
errors cannot be attributed to missing forecast information using this judge.

Small versioned records: [final report and jobs](evidence/final-report.json),
[all ten answers](evidence/answers.json), [reused baseline](evidence/baseline.json),
[private evaluation key](evidence/private-key.json), [CPU audit](evidence/input-audit.json),
[readiness](evidence/readiness.json), [freeze01](evidence/freeze.json),
[freeze02](evidence/freeze02.json), [freeze03](evidence/freeze03.json).
Full packs, immutable source snapshots and raw job logs remain under the ignored
local/DGX outputs/gemma_presentation_2026-11-10 and DGX tmp/gemmapres-source* paths.
Original protocol prose incorrectly said three origins; closure corrects that
count to four without changing any case, label, analysis or execution artifact.
