# Bounded Gemma visible-fact check

The user said “Ok, run it” after the recommendation to test Gemma-4-31B on clear
saved videos with three simple questions. Execute this one pinned setup/check.
Preserve the earlier failed judges, their answers and every simulator bank.
No policy/Cosmos/simulator runs, training, broad model sweep or automatic fallback.

Use google/gemma-4-31B-it revision842da3794eaa0b77d5f08bae87a17459d91ff475.
Isolate Transformers5.5.0, HF Hub1.5.0 and regex2025.11.3 in a new overlay above
the existing read-only Torch2.7.0+cu126 runtime. Resolve transport dependencies
without replacing Torch, NumPy or the working runtime. Preserve exact installed
versions, wheel/source hashes and any failed setup. No host changes.
Setup<=900s/2GB, one model download<=1800s/70GB, CPU stages<=300s each.
Freeze semantic inputs, references, prompt, thresholds and hashes before GPU
inference. Only healthy freshly idle locked GPUs1/2/3, excluding GPU0 by UUID.
Use FP16/eager, explicit memory caps, no CPU/disk offload or native BF16/FP8
assumption. Deterministic greedy generation, thinking disabled,256 new tokens.

There are12 qualification requests split into two compatibility probes and ten
remaining cases. The first pair checks load/sharding, finite logits, token/pixel
correspondence and output parsing; semantic accuracy is graded jointly after
all12. The pair is not repeated or used for prompt tuning. GPU timeouts900s,
1200s, then600s for four generated-content requests conditional on passage;
at most16 model calls/2700 GPU-job seconds (8100 device-seconds on three GPUs).
Stop if compatibility or basic factual qualification fails. No plan ranking
is allocated by this check.

Inputs: three synchronized camera clips, eight saved frames/view, original
timestamps at20Hz and official canonical actual-image processing. Gemma's own
video processor uses70 soft tokens/frame. No outcome labels, private traces,
source IDs, seeds or native goal geometry enter inference. No upscale is
described as adding detail. Final endpoints and any duplicate/padding are
explicitly inventoried; actual future intermediate frames never enter generated
clips. GPU numerical checks do not establish native numeric equivalence.

Judge only the last visible state: (1) is the mug clearly away from its starting
counter position, (2) is it under the dispenser, and (3) is it there with the
hand released/withdrawn? Answer yes/no/unclear for each plus short visible
evidence. A black final image is unobservable even if earlier context is real.
Whole-black and black-final clips invoke the model; no wrapper forces its answer.
The three questions are factual progress indicators, not success probabilities
or a redefinition of native completed-task utility.

Nine real cases: missed-grasp210 at128 and211 at600; human-held212 plans195/196
at128; human positioned/held212 at176; released212/214/215/217 at242/250/260/261.
References combine preserved user judgments, existing native geometry/contact
evidence and pre-inference visual inspection. Tiny counter shifts are not clear
movement away from the initial counter position. Tilt is not graded. Add one
all-black, one real-history/black-final and one exact duplicate of released212.
Cases sharing an origin are not independent trials; these reviewed development
data provide a functional check, not a population accuracy estimate.

The frozen gate allows small differences: >=90% of27 clear fact answers correct,
>=80% definite coverage and>=90% macro balanced accuracy across the three facts
(abstentions count as errors). Released-positive recall>=75%, no false released
among nonreleased cases, both missing-input controls all unclear, duplicate
facts consistent, zero invalid answers. Do not require verbatim human reasons
or agreement on human-ambiguous generated images. Do not pass an all-unclear or
constant answer model by exploiting class imbalance.

If passed, evaluate four saved generated195 endpoints210–213 with identical
legal pre96 history and no actual112 frame. Human210/213 held labels support
moved=yes/under=no/released=no;211/212 remain unknown, not mandatory model
abstentions. Report their content agreement separately, without using realized
physical outcomes as labels of an imagined picture. Even passage gives only
provisional factual assistance; comparison/utility experiments remain separate.

Strongest objections: simulated224 images hide contact details; sparse saved
frames are not dense video; multicamera inference is an adaptation; FP16 on V100
and a newer runtime need explicit checks; one reviewer/few origins limit claims;
and short visible progress is not eventual task success. These motivate the
bounded gates, unknown labels and retained native outcomes, not new allocation.

## Preserved FP16 failure and one native-dtype setup correction

The first GPU compatibility request loaded entirely on GPUs1/2/3 but failed on
nonfinite FP16 prefill logits before generating any answer. Preserve the failed
profile; do not interpret missing answers as incorrect task judgments. Larger
semantic stages for that profile are stopped.

Within the user-authorized model setup, freeze [one bounded BF16 correction](../configs/gemma-bf16-repair-2026-11-10.json)
before any further GPU call. The pinned official checkpoint declares BF16;
the correction changes only runtime precision to that published format, with
no new download or prompt/reference/gate change. V100 native BF16 support is
not assumed: finite actual model logits must be measured. One two-request
compatibility stage, then the same ten qualification requests only if passed;
no further automatic precision/model repair if it fails. Max13 case attempts
including the failed FP16 prefill,<=2700 total GPU-job seconds, original three
idle/locked GPUs and memory limits unchanged. The four generated requests stay
unrun: only three requests would remain under the original16-attempt ceiling.

Strongest objection: choosing a precision after failure could hide instability
or change behavior. Keep the failed FP16 run, exact runtime/source hashes and
new dtype distinct; no semantic answer had been observed, and the selected
dtype is the checkpoint's existing published format, not one chosen to improve
case accuracy. This is a bounded setup correction, not a relaxed factual gate.
