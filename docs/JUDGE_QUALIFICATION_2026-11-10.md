# Judge qualification before further collection

The user requested validation of the judge and selected a local DGX model on
10 November. This authorizes bounded setup and evaluation on existing saved
data. It allocates no new simulator episodes, Cosmos proposals or training.
The machine restrictions and all completed banks remain in force.

## What must be demonstrated

1. Recognize present visible state in real images: clear lift near the hand,
   and native task completion now. Missing evidence must permit abstention.
2. Separately demonstrate that scores predict completed-task outcomes under
   the declared continuation, and improve selection over retaining plan one.
3. Independently validate interpretation of generated images. A real-image
   pass does not transfer automatically; realized outcomes are not ground
   truth for the contents of an inaccurate generated image.

Only stage 1 is executed here. A readiness record must keep stages 2 and 3
unqualified. Future judge-dependent collection must name its validated scope
and pass a preflight rather than inheriting success from a parser/unit test.

## Frozen evaluation and stopping rule

[Configuration](../configs/judge-qualification-2026-11-10.json) freezes the
official Qwen3-VL-8B-Instruct revision, prompt version, split, selection rules
and budgets before inference. Use FP16/eager attention on one freshly checked
idle allowed DGX GPU. No remote model code, host installation, shared runtime
edits, automatic retry, model sweep or prompt repair. Reuse the existing
Transformers environment read-only, in an isolated network-free container.
CPU import/preprocessing is bounded to 300 seconds per job. Download at most
22 GB to RAID in 1800 seconds; no model weights enter Git.

Development origins: 210/212/214/216. Locked prompt-test origins:
211/213/215/217. All descendants of an origin stay in one split. The researcher
already knows these outcomes: this is a prompt holdout for a stateless model,
not an unseen population test. Labels are private to the grader.

For each source episode, take four deterministic saved boundaries: initial,
first clear lift (fallback128), first placement with hand still near
(fallback240), terminal. Keep absent events and ambiguous references. Add the
12 original full32/repeat0 actual endpoints as a regression panel. Each split
has22 base cards, two all-black controls and four concealed repeats:56 calls
maximum. First run only the eight frozen development sanity cases. Stop if
any known base reference is wrong, black evidence elicits a definite answer,
the duplicate disagrees, or output is malformed. These are necessary checks,
not a statistical certification. No failing case is replaced.

If sanity passes, finish development; only if its frozen gate passes may the
locked28 run. Each GPU stage has an1800-second timeout, total5400 seconds.
Coverage and balanced recall (abstentions count as misses) must each be at
least0.80, completion false positives zero, black abstention and repeated-answer
agreement complete, malformed outputs zero. These thresholds are prospective
engineering screens; this small correlated panel cannot establish a low
population error rate. Report each class and originating episode, simple
constant baselines, missingness, references excluded as ambiguous, and all
failures. Never count frames as independent episodes.

## Reference and input contract

The answer key uses saved private traces, with no simulator execution.
`clear_lift_near_hand=yes` means rise>=4cm, no counter contact, hand<12cm.
`no` means counter supported with rise<=1cm, or hand>25cm; other states have
an ambiguous reference. This is a visible progress proxy, not secure grasp.
`task_complete_now` uses the unchanged native predicate: XY<4cm, abs Z<10cm,
hand>25cm. Audit it against the saved native flag. Earlier frames are never
labeled by eventual episode success.

Each request has instruction, three anchor views and three target views,
opaque ID and the frozen question. It has no seed, timing, outcome, telemetry,
source filename, score or group label. Images use the pinned official
evaluation JPEG/crop preprocessing, not a new camera transform. Input hashes
and preprocessing function hashes are retained. A judge sees only its public
partition; grading keys are never mounted in its container. Decode responses
strictly as yes/no/unclear for each feature with a short visual reason.

## Strongest objections and limits

Native centimeter/distance thresholds may be invisible at224 pixels; failure
can expose insufficient evidence rather than a defective VLM. The lift label
is an explicit proxy and does not prove grasp stability. Selection uses known
events and only eight originating episodes, with scene confounds and repeated
states. An exact duplicate checks input/context stability, not robustness to
camera changes. FP16/eager execution is an engineering choice, not native
numerical equivalence. Recognition, eventual utility and generated-image
interpretation remain different claims. A local8B model is one feasible
candidate, not an endorsed best evaluator or new research method.

The historical assistant labels remain unchanged. Any retrospective check of
them is labeled as such and is not a new blind human or model experiment.

## Primary reading motivating the checks

* [FailBench](https://arxiv.org/abs/2609.03611): abstract only; reported contact
  difficulty and success bias motivate explicit positive/negative controls.
  The HF full-text command returned empty output; full-paper/code audit is
  unresolved. No benchmark number is evidence about our judge.
* [RoboReward v1](https://arxiv.org/html/2601.00675v1): selected dataset/human
  verification sections and appendix failure analysis, not a full read.
  Placement-versus-held ambiguity motivates completion/near-completion checks.
* [Du et al.,2023](https://proceedings.mlr.press/v232/du23b.html): abstract
  only; motivates independent human labels and generalization tests.
* [Official Qwen card](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct):
  quickstart and architecture/model metadata inspected; revision pinned in
  config. Runtime compatibility and task competence require our own checks.

## Executed status

The first eight-request screen ran and failed on10 November. Both larger stages
remain unexecuted. Configuration, prompt and public packs were not changed after
answers. See the [completed report](../diagnostics/judge_qualification_2026-11-10/README.md).
One CPU-only launcher typo was corrected in a preserved second setup attempt;
no model/GPU job was retried. A human visibility review is prepared, not labeled.
