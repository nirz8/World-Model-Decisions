# Local judge qualification

**The local judge runs successfully on DGX but failed its first capability
screen. The larger evaluation was stopped.** This is a concrete reason to keep
it out of research attribution until its questions and visual accuracy improve.
The subsequent user review also shows that the lift-positive controls were not
visually obvious; see the human-review findings below.

One pinned Qwen3-VL-8B-Instruct model evaluated eight saved-image requests:
six real states from three originating episodes, one black-image control and
one concealed duplicate. No new simulator episodes, Cosmos calls or training
were run. The original research banks and24 historical judgments are unchanged.

## Measured result

| Check | Result |
|---|---|
| Recognize lifted states near the hand | 2/3 |
| Recognize non-lifted/hand-away states | 2/3 |
| Recognize task completed now | 0/2 |
| Recognize task not completed now | 4/4 |
| Abstain on black images | Both questions: yes |
| Concealed duplicate | Same answers, including the same mistake |
| Strict JSON responses | 8/8 valid |

The balanced recall for lift is0.667; for completion it is0.5, equal to always
answering “not completed” on this tiny panel. Every real state received definite
answers, so the errors were not hidden by abstention. These are engineering
screen results, not population accuracy estimates. There are six base cards
from three origins, not eight independent research trials.

The strongest clear error is the initial counter state210: anchor and target
images are identical, the mug rests on the counter, and the hand is33.48cm away.
The judge calls it lifted near the hand, both times. It also misses source212's
first selected lift:5.05cm rise,3.53cm hand distance and no counter contact.
The actual placement-with-hand-near control212/176 is correctly distinguished
from completion.

Both native-completion disagreements require more care. The hand is26.03cm
and25.16cm away, just beyond the unchanged25cm native threshold. The model says
the hand is still close and does not recognize completion. This can reflect
insufficient visible distance evidence as well as model error; a private
centimeter predicate is not automatically an independently verified visual
label. The failed screen remains failed. Do not redefine native task utility
or turn these disagreements into evidence of inaccurate generated futures.

## Input and execution audit

The44-base-card suite was frozen before inference:32 deterministic source
episode boundaries and12 prior full32/repeat0 actual endpoints. Development
origins210/212/214/216 and locked origins211/213/215/217 do not overlap. Four
duplicates and two black controls per split give a56-request maximum.
Only the first eight development requests ran; the remaining20 development
and28 locked requests were never launched. No prompt repair or model sweep
was attempted.

All48 selected observation NPZs were hash-checked before CPU preprocessing.
The extracted official JPEG/crop functions match the prior canonical review's
function hashes exactly. Six legal RGB images and a fixed prompt were the only
model evidence. Private simulator traces and grading keys were not mounted in
the network-free inference container. An analyst inspected the initial state,
missed lift and terminal contact sheets after grading; this is an input audit,
not a new blind human review. Native labels were independently recomputed from
the saved predicate and checked against native flags.

The official model revision is`0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`.
The read-only existing runtime uses Torch2.7.0+cu126, Transformers4.57.1 and
FP16/eager attention on one idle V100. Weight/config hashes are recorded in
[runtime evidence](evidence/model-runtime.json). Download:17,545,908,741 bytes,
184.20s. GPU job:`judge-20261110-sanity`,95.47s wall time,8 requests,
17,780,768,768 peak allocated CUDA bytes. It finished10 November10:20:26 UTC.
Both allowed devices were idle afterward; no other process was terminated.

The first CPU launcher omitted its SIF argument and failed before entering the
container. It was preserved and corrected once; the second CPU probe passed.
No model/GPU job was retried. Download chmod and inference kernel-cache warnings
were preserved; no host permissions or software were changed. Sampling-default
warnings do not change the explicit greedy generation setting.

## What follows

First check **visual answerability**. The generated local
`outputs/judge_qualification_2026-11-10/human-visibility-review.html` shows the
same eight requests with plain yes/no/unclear questions, while hiding model
answers and simulator labels. It saves human responses separately and does not
send images online. Browser inspection found48 loaded images, no horizontal
overflow and no entered answers during preview. The user subsequently completed
all eight cards; those responses are preserved separately below.

For each mismatch, distinguish wrong object identification, lift perception,
hand withdrawal visibility and a native boundary that cannot be seen. If a
person cannot resolve a state, retain that as an observability limitation and
use independently labeled visible content for the visual-recognition question;
keep native success as the unchanged outcome measure. Do not silently discard
hard cases. A possible later development-only input repair is clearer target
object grounding and separate questions; the identical-frame hallucination
means removing anchor images alone cannot explain all errors. Any repair needs
a new frozen bounded protocol and must preserve these failed answers. No repair
inference or additional collection is allocated by this report.

Only after a repaired development screen passes should the locked partition
run. Even a real-image recognition pass would leave generated-image content
validation and completed-utility ranking unqualified. Those require independent
content judgments and comparison against first-plan, constant/uniform and direct
history/action outcome baselines under the declared continuation. A lift
classifier cannot automatically score later placement or tipping failures.

The [readiness record](evidence/readiness.json) is explicitly false. The new
`scripts/check_judge_readiness.py` refuses an unqualified scope; the DGX launcher
also checks the recorded preceding stage before either larger stage can run.
This is the operational change: qualify the measurement instrument on saved
controls before collecting judge-dependent comparisons.

## Reproduction and evidence

[Frozen protocol](../../docs/JUDGE_QUALIFICATION_2026-11-10.md),
[configuration](../../configs/judge-qualification-2026-11-10.json),
[suite hashes](evidence/suite.json), [grade](evidence/grade-sanity.json),
[all responses](evidence/sanity-responses.json), [input audit](evidence/input-audit.json),
[setup terminals](evidence/setup-jobs.json), [closing check](evidence/closing.json).
Large images, weights, full inputs and runtime logs stay in ignored storage.
The local/DGX bulk root is`outputs/judge_qualification_2026-11-10`; model weights
are only on DGX at`models/judge-qwen3-vl-8b-0c351dd`.

Code-only verification:71 tests pass, including nine qualification tests for
privacy, constants, abstention, invalid outputs, repeats, present-state labels
and scope refusal. These tests validate bookkeeping/gating, not model skill.
Model skill evidence is exclusively the executed eight requests above.

After the run, public-ID/image-filename validation was hardened; the prompt and
image packs did not change. [Execution provenance](evidence/execution-provenance.json)
records the source hashes, and [this reverse patch](evidence/restore-executed-module.patch)
reconstructs the exact executed module from the committed version. No inference
was repeated after that change.

## User review received10 November

[Exact answers and notes](evidence/human-review.json) match the frozen pack and
all eight IDs. [Separate interpretation](evidence/human-review-analysis.json)
retains each structured answer, note, model answer and simulator reference.
The historical model grades above are unchanged; this review qualifies their
interpretation rather than retrospectively changing the screen.

* Cases2/5: the user cannot confidently tell whether the mug is lifted.
  Case3: the user answers no to lift, noting it is under the dispenser but still
  held. Thus none of our three simulator-proxy lift positives is confirmed as
  an obvious positive by this reviewer. The question can mix elevation above
  the original counter, free lifting and placement while still held. In case3,
  machine contact is already true: absence of counter contact does not establish
  absence of support elsewhere. We need to repair the visual reference/rubric
  as well as investigate the model.
* Cases4/6: the user marks placement with hand withdrawn yes, while the model
  says no on both. The case6 note separately calls the tilted mug a failure.
  Preserve both answers: native placement/withdrawal can succeed without an
  upright usable mug. Do not flip prior success labels; a future quality measure
  must be separately defined before its use.
* Cases1/8: human no/no is consistent. The images are an intentional exact
  repeat of the initial no-action state; the judge consistently invents a lift.
  Case7's black images are also an intentional abstention control, not a sensor
  failure. The review should have explained that it contains controls.
* The cards are selected snapshots, not a continuous video. Cases1/2 use
  different originating episodes; cases2/3 are212 at128/176. Missing intervening
  motion in the presentation does not mean the robot skipped a lift. Future
  review should distinguish independent cases and show short saved sequences
  where temporal evidence is necessary.

The six real cards have no human yes lift label, two unclear lift labels, and
four no lift labels. All six human completion answers match native flags;
this does not establish general visibility of the exact distance threshold.
One reviewer is not consensus, and the user had seen aggregate model results
before the form even though per-case model answers and native labels were hidden.
The notes also use comparisons across cards. Do not call this a completely
independent naive blind test.

Readiness remains false. Next define separately visible holding/support,
placement/withdrawal and functional-quality questions, and adjudicate their
answerability using saved-image sequences before allocating a judge repair.
No additional model, simulator or GPU work was run for this review.
