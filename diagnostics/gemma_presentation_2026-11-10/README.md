# Gemma presentation diagnostic: useful detail, still an unreliable judge

**11 November interpretation correction:** the frozen field `released` is the
combined condition **mug under dispenser AND hand withdrawn**, not simply
“hand empty” or “not holding.” Counter211 visibly has an empty hand. The
review page now displays “Placed + hand withdrawn”; all frozen prompts,
references, model answers and scores remain unchanged. Agreement on the
combined no does not establish hand-state recognition. See the user feedback
and methodological reassessment below.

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

## User feedback and methodological reassessment,11 November

The user observed that counter211 has an empty final hand in the right and
wrist views and questioned the repeated qualification loop. Both saved images
were inspected again; the hand is visibly empty. For the separate endpoint
question “hand empty?” the answer is yes. The original combined condition is
no because the mug is not under the dispenser. An endpoint alone does not
prove that an earlier release event occurred; never grasping also yields an
empty hand. Our short display label and hand-state interpretations obscured
this distinction. This is a question/display-design problem, not a reason to
rewrite old answers under a new question.

Some model explanations independently claim a held mug in counter211; those
remain visible errors. The stills70 explanation correctly says the arm has
moved away, while answering no to the combined placement condition. Therefore
agreement on the no alone says nothing about hand-state recognition. Earlier
“release recall” numbers concern positives of the compound predicate, not
accuracy of a standalone holding/not-holding classifier. They must not be used
as the latter. [Feedback, display hashes and unchanged artifacts](evidence/label-clarification-2026-11-11.json).
The original HTML is preserved beside the clarified page. No inference or
regrading occurred.

**Recommendation for discussion, not a new experiment allocation:** end
open-ended general-VLM qualification as the next project milestone. We do not
need a perfect scorer to measure whether its choices help. Use actual simulator
outcomes under the frozen continuation as independent evaluation truth, retain
repetitions and whole-origin uncertainty, and assess each selector by the
success of the plans it chooses. A scorer can be imperfect and still improve
choices; a correct-looking explanation does not establish such improvement.
The current numeric qualification gates were below100%, but making repeated
factual screens the prerequisite for all progress has become unproductive.

This decision-level evaluation machinery and native-value/first/uniform
baselines already exist. Do not present rerunning them as a new milestone.
The completed48-run bank shows first-plan4/12, native-value3/12 and same-bank
best4/12. No observed alternative beats the first plan; uncertainty with three
continuations and four selected origins remains substantial. Thus a better
judge has no demonstrated gain over retaining the first plan to recover in
this bank. The next prospective design should specify a scientifically
motivated contrast in candidate strategies or a decision boundary, with a
fixed collection budget, matched action-conditioned forecasts, unchanged task
utility, and retention of every success/failure/unknown. First test whether
that contrast supplies repeatable useful choices. Do not hunt until an
improvement appears, reuse a forecast after modifying its actions, or repeat
already completed full32/feedback16 or cached-tail controls as new evidence.

Cosmos already generates both future images and a value readout
([official project](https://research.nvidia.com/labs/cosmos-lab/cosmos-policy/)).
A judge-free decision/value analysis is therefore available, and its local
baseline is already measured. This does **not** make values calibrated success
probabilities, nor does it solve the original predicted-versus-realized visual
information question. Simulator state labels only actual states/outcomes; it
cannot label what an imagined picture depicts. That later attribution still
needs independently checked narrow measurements or human labels with explicit
ambiguity, grouped validation and uncertainty. A failed finite visual probe
cannot establish absent predictive information. Keep privileged state in
evaluation/explicit oracle arms, out of deployable selectors.

Strongest objections: outcome evaluation alone cannot distinguish forecast
error from scoring error; a biased candidate panel can manufacture headroom;
a short future may not determine eventual completion; current data are tiny
and inspected. These remain explicit limits. This recommendation changes the
next milestone, not the task objective, and endorses no new algorithm. No new
GPU/model/simulator jobs, training, download or collection was launched.

Source reading: on11 November, read the official Cosmos project abstract and
horizon paragraph (web lines3–7 and40–42), not the full paper. It describes
joint future-image/value generation and RoboCasa's differing execution/prediction
horizons. The existing pinned source and local measured baseline remain the
execution evidence. A Dreamer Nature search result was also located, but its
page fetch failed through the publisher redirect; no new claim relies on it.
