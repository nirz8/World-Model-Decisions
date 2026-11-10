# Completed saved-motion judge check

**The judge remains unqualified.** It answered10 saved-clip controls, then stopped
before the24 conditional plan comparisons. Both released endpoints were called
held/moving. It also answered held/moving when the final frames were black.
This failure does not depend on demanding exact agreement with ambiguous human
answers. No further automatic retries belong to this completed allocation.

The user authorized the genuine-motion recommendation and subsequently objected
to exact human/model matching. The [protocol](../../docs/ROBOREWARD_MOTION_CHECK_2026-11-10.md)
and [configuration](../../configs/roboreward-motion-2026-11-10.json) were revised
**before inference**: tolerate adjacent progress stages, grade clear references,
and leave human-unclear generated cards ungraded. No model answers were seen
before the revision. The prior two failed cycles are unchanged.

| Check | Result |
|---|---|
| Initial mug remains on counter | Correct, score2 |
| Two human-confirmed held endpoints, same origin212 | Both score3, correct |
| Positioned but held | Score3 versus reference4; permitted small error |
| Two released endpoints, origins212/214 | Both score3; two-stage errors |
| Four-stage mean distance error | 0.833, exceeds provisional0.5 cap |
| Definite coverage / output format | 6/6; all10 valid |
| Same-history endpoint swaps | Counter swap3 wrong; released swap4 acceptable near-completion |
| Black final frames after visible history | Score3, fails missing-evidence control |
| Exact duplicate | Same score/tilt |

Exact stage agreement3/6 is descriptive, not the pass criterion. Tilt is
separate and was missed on the tilted released mug; native simulator outcomes
are unchanged. These are six reviewed frames from three originating episodes,
not a statistically reliable population-accuracy estimate. No generated-content
agreement or plan-selection performance was measured in this run.

## Input and execution evidence

The clips contain two distinct saved historical frames, one saved endpoint and
one endpoint repeat for temporal padding. The initial negative is intentionally
static. The two endpoint swaps are nonphysical recognition controls. The model
receives three separate synchronized camera clips, no source/outcome fields.
Missing-endpoint abstention was tested on the model, not forced by the wrapper.

CPU canonicalization used19 saved observations and the same pinned official
flip/JPEG/crop/resize functions as the earlier bank. Existing reviewed endpoints
were reused byte-for-byte. All24 prepared plan clips have exactly equal80/96
history within each origin and96 matches the canonical comparison anchor.
Actual112 is excluded from both predicted/actual arms. Generated endpoints
are decoded model-domain images, with no extra flip or crop.

The CPU audit sees four frames/view, grid[2,14,14] for each camera and294 video
tokens. RGB values are nonempty and finite. The previous two-frame static-video
probe used[1,20,20], so this is **not a pure motion-only causal ablation**: the
processor also changes the spatial grid with frame count. No claim that dense
rollout video or all possible adapters fail follows from this check.

Installed pinned RoboReward revision3a185b4 runs FP16/eager/greedy with the
unchanged existing runtime. All three owned jobs succeeded and are terminal:
CPU preprocessing6.63s, CPU audit8.88s, GPU controls34.39s wall time; peak
allocated CUDA17,809,040,896 bytes. GPU2 and GPU1 were idle at closing. The
excluded device was untouched. No download, simulator, Cosmos or training job
ran.83 local unit checks and whitespace check passed; the readiness guard
correctly refuses the unqualified scope.

Small records: [grade](evidence/grade-controls.json),
[all answers](evidence/answers.json), [final report](evidence/final-report.json),
[readiness](evidence/readiness.json), [CPU audit](evidence/cpu-input-audit.json),
[freeze](evidence/suite.json), [execution hashes](evidence/execution-provenance.json)
and [terminal jobs/closing telemetry](evidence/jobs-and-closing.json).
Ignored bulk artifacts remain in`outputs/roboreward_motion_2026-11-10` locally
and on DGX. Preprocessing used preserved source snapshot01; token audit/inference
used snapshot02, reflecting the user's pre-inference acceptance amendment.

## How the literature changes the evaluation design

These are source claims from selectively read primary papers, not new executed
measurements or a comprehensive review:

- [RoboReward v2](https://arxiv.org/html/2601.00675v2), §§3,4.3,5.1,A.3:
  mean absolute error on1–5 progress labels; one human verifier per test example,
  with mismatched examples discarded. Its reference construction is not
  multi-rater consensus. Our four-stage distance is distinct from its1–5 MAE.
- [Confidence Calibration in VLAs v3](https://arxiv.org/html/2507.17383v3),
  §3.4: compare reported success confidence against realized episode outcomes
  with ECE, Brier and log-loss. It studies confidence proxies and their empirical
  validity; action likelihood is not success probability by definition.
- [RoboWorld v1](https://arxiv.org/html/2607.01060v1), §5.3 and AppendixB:
  compare generated-rollout policy evaluations with real-world policy rankings;
  use an explicit artifact-aware rubric and stable external views. Aggregate
  policy correlation does not guarantee correctness for an individual candidate.
- [FailBench v1](https://arxiv.org/html/2609.03611v1), §§3–4:
  evaluate binary execution detection using balanced accuracy across sources;
  contact-dependent success remains particularly difficult. This is completed
  rollout recognition, not validation of a prediction's counterfactual accuracy.

Our interpretation for this project is to keep three questions separate:
(1) can the evaluator recognize task facts in actual saved observations,
(2) do action-matched predicted facts agree with realized facts at the same
horizon, and (3) does ranking the predictions choose a plan with better native
continuation utility? Ambiguous visual content is unknown, not a failed rollout
or a mandatory human/model match. Definite predictions can be right despite a
human's uncertainty, particularly when clips provide more information.

Proposed evaluation improvements, **not newly allocated jobs**: use objective
simulator facts for actual outcomes with the same native task definition;
record small ordinal errors separately from wrong object/grasp/release facts;
report judgment coverage and errors together; use probabilities/proper scoring
rules only after a success-probability interface is defined and evaluated;
compare within-origin rankings and actual selected-plan outcomes against first
plan/uniform baselines. A tolerable average labeling error alone does not justify
using the judge to attribute prediction-versus-scoring failure. This check
narrows the current limitation to the adapted judge/interface, not a universal
absence of useful information in the forecasts.
