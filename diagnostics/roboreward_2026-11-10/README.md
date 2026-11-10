# RoboReward quick qualification

**RoboReward-8B is installed and executes on DGX, but this cycle did not qualify
a usable judge.** The still-image screen failed0/4 clear reference states.
A two-case static-video encoding check passed1/2 and assigned the same score to
the initial counter state and a released mug. The larger test and plan-ranking
stages were not launched. No new simulator episodes or Cosmos queries ran.

## What ran

The user authorized one quick setup/evaluation. The frozen main plan contained
20 qualification requests and24 saved matched endpoints, conditional on real
control passage. The first8 requests used three simultaneous target views,
the four visible milestones represented by scores1–5, explicit unclear, and a
separate tilt flag. Of these,6 were real states from three origins, one a black
control and one an exact repeated initial state. The two human-ambiguous lift
cards were retained but did not receive invented clear references.

| Clear reference | Expected stage | Model output |
|---|---|---|
|210 initial|Not picked up|Held/moving, score3|
|212 under dispenser, still held|Positioned/held|Held/moving, score3|
|212 released|Released|Held/moving, score3|
|214 released, tilted|Released; tilt separately|Positioned/held, score4; tilted yes|

All7 actual model calls returned valid JSON. The exact repeated initial state
received the same wrong answer. The all-black request was rejected by the
wrapper before inference; record that as an input guard, not model recognition.
Real-stage agreement0/4 and released-positive recall0/2 fail the prospective
90% agreement/80% coverage gate. These few cases reject this adapter; they do
not estimate population accuracy or compare the published video benchmark.

## Bounded video-format check

RoboReward's official interface is video. After the image screen failed, a
prospective two-request media-compatibility amendment was frozen within the
original44-request ceiling. It changes only the input-format description and
uses the same stage rubric and original RGBs. Each camera image is repeated
twice as a static clip; there is no added movement evidence. Both initial210
and clean released212 must be correct; a two-case pass would not itself qualify
anything. This is a post-failure engineering diagnostic, not a new held-out test.

The counter state received score2, correctly not-picked. The released mug also
received score2, incorrectly not-picked. The model therefore fails even this
large visible-progress contrast. The frozen stop condition was reached; no
additional prompt, model or input candidate was tried afterward.

A CPU payload audit checked all three nonempty RGB tensors, normalized pixel
range[-1,1], and exact agreement between expected/observed video-token counts.
The image route used14x14 patch grids; the video processor produced20x20 grids
through its default resize. Source images remain224 RGB, but this is not a
controlled ablation of media tokens alone: preprocessing size also differs.
The first CPU video check failed because the installed official processor
requires sampled-frame indices. It was preserved and corrected once before
GPU execution. Neither model/GPU job was retried.

These are static-view adapters to a video-trained model. No genuine motion clip,
published video recipe, native numerical parity or causal failure explanation
was qualified. The input audit rules out missing/empty token payloads; it does
not prove that software, numerical or presentation effects are absent.

## New human references

The user completed the six-card review with model answers and simulator labels
hidden. The exported pack hash and all IDs match. Exact answers/notes are
preserved separately from all model answers.

* Actual212 plans195/196: both clearly held/moving, not tilted. The user notes
  their similar appearance. These are two candidates from one originating
  state, not independent episodes.
* Generated213/195 and210/195: held/moving, not tilted; the latter has a note
  about wrist distortion.
* Generated211/195 and212/195: unclear, with color/distortion concerns.

These are useful content references. They are not generated-image labels
inferred from realized outcomes. Because the earlier control gate failed,
the model was not subsequently run on this six-card content panel or the full
plan bank. Those agreement/utility measurements remain unmeasured, not failed
by assumed missing scores. One reviewer and previous aggregate exposure do not
establish general reliability or independent population validation.

## Resources and stopping state

Pinned model:`teetone/RoboReward-8B` revision
`3a185b4fce2b1253643105be1f234ae618b9732f`. The same Qwen3-VL architecture
loads in the existing read-only Torch2.7.0/Transformers4.57.1 environment.
FP16/eager inference ran on freshly checked idle GPU1; GPU0 remained excluded.
No host software, driver, permission, training or other user's process changed.

Download17,550,295,790 bytes in153.07s to DGX RAID. Original8 requests used7 model
calls plus one wrapper abstention; the format diagnostic used2 calls. Total:
**10 requests,9 model calls,51.79s of bounded GPU-job wall time**. Peak allocated
CUDA memory17,790,793,728 bytes. All six owned jobs are terminal, including the
preserved failed CPU probe. GPUs1/2 returned idle. The12-test and24-plan jobs
never launched. No original bank, prior judge score or success definition changed.

The machine-readable readiness record remains false. Do not use these outputs
for predictor-versus-scorer attribution or as a qualified candidate selector.

## Next useful step

The next bounded compatibility test should use genuine short sequences from
saved observations, matching the model's video training more closely. For a
future-comparison interface, provide the same legal pre-decision history to
predicted and realized endpoints; do not give only the actual arm extra motion
or outcomes. Include a history-only or endpoint-swap control so history alone
cannot manufacture apparent forecast value. Reuse the six new human labels,
retain unclear generated cases and preserve native utility plus separate tilt.

That is a prospective proposal, not an executed or automatically allocated new
run. Another download/model sweep is not justified by this cycle. Simulator
outcome checks remain independently usable; this result concerns visual judging.

## Evidence

[Main protocol](../../docs/ROBOREWARD_QUICK_QUALIFICATION_2026-11-10.md),
[main configuration](../../configs/roboreward-2026-11-10.json),
[format probe](../../configs/roboreward-format-probe-2026-11-10.json),
[main grade](evidence/grade-development.json), [all main answers](evidence/development-responses.json),
[format grade](evidence/grade-video-probe.json), [video payload audit](evidence/video-input-audit.json),
[human answers](evidence/human-review.json), [human summary](evidence/human-review-summary.json),
[readiness](evidence/readiness.json), [final report](evidence/final-report.json),
[jobs/closing](evidence/jobs-and-closing.json), [sources](evidence/source-audit.json).

78 CPU tests passed before inference, including7 new tests for constants,
abstention, invalid/incomplete output, quality separation and private-input
rejection. They test bookkeeping and gates, not judge competence. The video
payload was additionally checked through the installed processor on CPU.
Raw images, packs, full logs and weights stay in ignored RAID/local outputs.
The [execution hashes](evidence/execution-provenance.json) and
[reverse patch](evidence/restore-first-video-cpu-source.patch) preserve the exact
first failed CPU helper despite its subsequent frame-index metadata correction.
