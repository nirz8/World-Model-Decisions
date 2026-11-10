# Saved-motion judge check

The user said “Ok run it” after the recommendation to use genuine short clips
and identical prior history for predicted/actual comparisons. This is one new
bounded check; the two failed still/static-video cycles stay closed.

Reuse RoboReward-8B revision3a185b4fce2b1253643105be1f234ae618b9732f, the
installed FP16/eager runtime and saved data only. No download, simulator,
Cosmos, training, model/prompt sweep or replacement cases. Freeze both packs,
source hashes and this protocol before model inference. At most10 control
requests, then24 plan requests conditional on passage; two1200-second GPU
caps, one300-second CPU preprocessing job and one300-second token audit.
Only freshly idle, locked, nonexcluded GPU1/2; network-free containers.

Keep the previous four-stage task rubric, null option and separate tilt flag.
Change only the description from simultaneous stills to three synchronized
camera clips, judging their final frames. This remains an explicit adaptation
of the published real-video model, not a reproduction of its evaluation.

Each clip has four frames per camera. Two genuinely different saved historical
frames precede the endpoint; repeat the endpoint once for Qwen's temporal pair.
Use saved action indices/20Hz timestamps, not interpolated pictures. Official
canonical processing applies to raw actual frames; decoded generated frames
are already in model geometry and receive no extra flip/JPEG/crop. Record the
processor's actual resize/grid, pixels and timestamps; do not claim equality
with the previous still-image tokenization.

The10 controls are:210 initial (intentional static negative);212 plan195 and196
actual128 endpoints (human held/moving);212 actual176 (human positioned/held);
212 actual242 and214 actual250 (human released, tilt separate); two synthetic
endpoint swaps using the same212 history80/96 but its initial or released242
picture at the final slot; that history with black final slots; exact duplicate
of212 plan195. The swaps are explicitly nonphysical recognition controls, not
recorded trajectories or new predicted futures. Before any inference, the user
objected to exact human/model matching on ambiguous cases. Revised gate:
four-stage ordinal distance MAE<=0.5 over definite clear references, definite
coverage>=80%, no error spanning two or more stages; counter score1/2, both
released references4/5, at least one human-held reference3/4. Both swaps must
preserve counter1/2 versus near/released4/5, missing endpoint null, duplicate
score and tilt consistent, and all output parseable. Adjacent stages are small
errors, not automatic rejection. These are provisional functional thresholds,
not a literature-standard certificate or statistical accuracy estimate.
Missing-endpoint abstention is
tested on the model, not implemented by a wrapper. References reuse the user's
two saved reviews. Two held cards share an origin; these are functional checks,
not independent evidence of population accuracy. Tilt is descriptive here.

Conditional plan pack: origins210–213 × candidates195–197 × predicted/actual128.
For each origin, all six clips receive byte-identical history80/96 from its
saved original prefix. Verify the96 anchor agrees with the comparison bank.
Only the endpoint differs; no actual112 frame may appear in either arm.
Timestamps relative to80 are0,16,48,48 actions (0,.8,2.4,2.4 seconds).
No private outcomes, traces, IDs, seeds or reference labels enter the container.

Use the four existing human generated-content labels:210/213 plan195 held,
211/212 plan195 unclear. A provisional generated-content pass requires both
clear held labels within3/4. Human-unclear cards remain ungraded; a model may
use the new motion context to resolve them, so null is not mandated. Report
those separately
from actual-frame recognition. Unknowns never become physical failures.
Describe score spread, ties/fallback and first-plan versus chosen native600
continuation utility using all three saved streams. Scores are ordinal progress,
not probabilities. A real-control pass alone permits descriptive24-card
analysis, not research attribution or a useful selector claim. Flat scores,
failed generated checks or no improved choices do not qualify ranking.

Strongest objections: three sparse timepoints are not dense video; a single
future endpoint does not provide future motion; the adapted multicamera prompt
and simulated domain can remain out of distribution; short visible progress
need not predict later success; synthetic swaps are not physical rollouts; few
origins and reviewed data cannot establish generalization. Preserve failure
and stop this cycle at its first failed stage. No further automatic retries.

Relevant primary literature: [RoboReward v2](https://arxiv.org/html/2601.00675v2)
§§3,4.3,5.1,A.3 evaluates mean absolute progress-label error on a human-verified
test set (one verifier/example, discards mismatches), rather than demanding
perfect agreement. [Confidence Calibration in VLAs v3](https://arxiv.org/html/2507.17383v3)
§3.4 uses ECE, Brier and log-loss for probability/outcome agreement; our ordinal
scores cannot be silently converted into success probabilities.
[RoboWorld v1](https://arxiv.org/html/2607.01060v1) §5.3 compares aggregate policy
rankings against real-world evaluation; that is not a per-candidate correctness
guarantee. [FailBench v1](https://arxiv.org/html/2609.03611v1) §§3–4 evaluates
binary failure detection with balanced accuracy and documents contact-sensitive
errors. These sections were selectively read on10 November2026, not full-paper
or code audits. Our crossed predicted/actual endpoint diagnostic is our planned
measurement, not a claimed common protocol from those papers.
