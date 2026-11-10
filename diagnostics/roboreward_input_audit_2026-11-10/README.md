# Black-endpoint investigation and larger-judge direction

The user questioned whether the black-picture answer indicated a serious bug
and asked about video performance and larger models. This investigation used
one180-second-cap CPU job; it loaded no model and made no GPU calls. Previous
failed model cycles remain closed and their grades/answers are unchanged.

## What was actually black

The motion control contained three camera clips, each with four frames:
real history80, real history96, black endpoint, repeated black endpoint. It was
**not an entirely black video**. The earlier summary left this distinction too
easy to miss. The model could use visible historical images; claiming it saw a
mug in wholly black evidence would overstate the observation.

The earlier RoboReward still-image all-black control was rejected by the
wrapper before inference. That is not evidence about RoboReward's own handling
of an entirely black video. Its categorical answer is also not a measured
confidence probability.

## Executed input check

`robopayload-20261110-audit` succeeded in9.2848s. Replayed the same pinned
processor, public pack, image hashes, fps and sampling parameters as the prior
motion run. Inverted the actual Qwen patch permutation and RGB normalization
for all120 frames across10 cases ×3 cameras ×4 frames.

- Every reconstructed RGB value equals its original saved PNG value exactly.
- For the missing-endpoint case, all three clips have black flags
  `[false,false,true,true]`. Final normalized tensor values are exactly-1.
- Video timestamp tokens are0.4s/2.4s per view, matching the merged temporal
  pairs from action indices[0,16,48,48] at20Hz.
- No ordering, dropped-endpoint or RGB corruption was found in this replay.
- No weights loaded, CUDA uninitialized, zero model requests.

This verifies the reconstructed processor path, not every possible GPU/model
runtime defect. The prior worker passes these processor tensors into a fresh
`generate` call for each case; it does not reuse a previous conversation or
explicit generation cache. Why the model overrides the missing final evidence
is not established. Historical-context inference, instruction limitations and
domain/input adaptation are plausible explanations, not measured causes.

The failed application-level gate remains valid: when asked to assess only the
visible final state, this setup neither abstained on missing endpoints nor
recognized the two released controls. That is insufficient for our attribution
experiment even though it does not prove a broken image loader or universally
incapable model.

## Intended model use versus our adaptation

The [pinned official RoboReward card](https://huggingface.co/teetone/RoboReward-8B/blob/3a185b4fce2b1253643105be1f234ae618b9732f/README.md)
specifies a real-robot rollout video, task text and1–5 progress answer. It does
not establish a trained abstention class, factual explanations, tilt detection
or our task-specific four-stage definitions. We requested all of those through
an adapted three-video prompt. Our sparse clips have only three distinct
moments, not dense rollout videos. The published intended interface has not
been reproduced here; preserving this distinction is necessary before
attributing every failed requirement to intrinsic model capability.

On our clips: initial counter and two human-held cards correct; positioned-held
one stage low; both released cards two stages low; missing final evidence
incorrectly scored held; only one of two synthetic endpoint swaps preserved the
coarse counter/completion contrast. Exact stage match3/6 was descriptive, not
the revised acceptance threshold.

In the authors' [RoboReward v2](https://arxiv.org/html/2601.00675v2), Table1
reports0.665 mean absolute error on the1–5 progress scale (not66.5% accuracy).
Table2 reports resulting policy success50%/80% on two tasks after RL using the
model's rewards; those percentages are not video-labeling accuracy.
The [FailBench v1](https://arxiv.org/html/2609.03611v1) cross-source binary
detection evaluation, Table1, reports macro balanced accuracy0.62 for
RoboReward-8B versus0.75 for Gemma-4-31B-it. The different targets and datasets
make these complementary rather than conflicting results. These are reported
primary-source measurements, not our reproductions. Selective reading: model
cards, configurations, RoboReward Tables1/2 and relevant evaluation paragraphs,
FailBench §§4.1–4.2 and Table1; no full training-code or benchmark reproduction.

## Practical larger-model choices

[Official metadata](evidence/larger-models.json) checked anonymously using
`hf models info` on10 November2026; no weights downloaded:

| Candidate | Evidence and setup | Two-byte weight estimate |
|---|---|---|
|[Gemma-4-31B-it](https://huggingface.co/google/gemma-4-31B-it)|Strongest open model in the cited FailBench panel; different architecture absent from our installed Transformers4.57.1; isolated newer runtime and V100 numeric check needed|58.25GiB|
|[Qwen3-VL-32B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-32B-Instruct)|Larger general-purpose vision/video model using the already-supported Qwen3VL architecture; lower setup cost; its skill on our task is unmeasured|62.13GiB|

Three idle32GiB devices are a reasonable capacity target for either model in
FP16, leaving more activation headroom than two devices. This is a weight-based
capacity estimate, not a measured working fit or speed claim. Each device has
separate memory and needs explicit safe model sharding. Preserve GPU0 exclusion,
fresh-idleness checks, shared-machine restrictions and the old runtime.
Gemma's [official configuration](https://huggingface.co/google/gemma-4-31B-it/blob/842da3794eaa0b77d5f08bae87a17459d91ff475/config.json)
names Gemma4ForConditionalGeneration and Transformers5.5.0.dev0; this is not a
guarantee that arbitrary latest CUDA/Torch wheels work on V100.

Recommendation, **not a newly launched model campaign**: prioritize a bounded
Gemma-4-31B-it compatibility and saved-video check; Qwen3-VL-32B is the lower
setup-cost alternative. Before comparing plan scores, test concrete visible
facts on clear saved real clips, including released positives and proper
missing-input controls. Keep ambiguous references unknown and allow small
progress differences. If retaining RoboReward as a reference, use its official
video/score prompt once rather than continuing to change the failed custom
adapter. A larger model is a candidate to validate, not a guaranteed repair.
No new weight download, GPU inference, simulator/Cosmos job or training ran in
this investigation. Any next model test needs its own pinned inputs, runtime,
budgets and stop rule; completed banks and previous grades remain intact.
