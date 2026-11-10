# Bounded RoboReward qualification

The user said “run your recommendations” after the quick-qualification proposal.
This authorizes one pinned RoboReward-8B setup, a roughly20-card check and a
saved-plan usefulness check. Preserve the failed generic judge and all banks.
No new simulator episodes, Cosmos queries, training or model/prompt sweep.

[Frozen configuration](../configs/roboreward-2026-11-10.json): development8,
test12, then24 existing matched predicted/actual plan endpoints; at most44
requests,3600 total GPU seconds, one22GB/1800s download and a300s CPU check.
Use the existing read-only environment, network-free inference and one freshly
idle allowed GPU. Stages cannot overwrite previous attempts. Stop larger stages
if real-state controls fail; no automatic repair/replacement allocation.

Use RoboReward revision3a185b4fce2b1253643105be1f234ae618b9732f. Its
[official card](https://huggingface.co/teetone/RoboReward-8B) describes a
Qwen3-VL model trained for1–5 progress rewards on real robot videos. This run
adapts it explicitly to three simultaneous target images; it does not claim
to reproduce the published video protocol. The same image interface is used
for generated and actual endpoints. No camera is presented as a later time.

Five native output numbers represent four visible milestones:1/2 not picked
up (no attempt/attempt),3 held/moving,4 under dispenser but still held,
5 under dispenser with hand released/withdrawn. Unclear is allowed. Tilt is
reported separately and never changes the existing native success definition.
The model sees no outcome, source label, origin, seed, trace or reference key.

Development8 reuses the prior six real cards, blank and repeated initial card.
The user's ambiguous lift cards have unknown stage references; do not manufacture
positives. The other references are initial not-picked, positioned-held, and two
released cards; the tilted released card remains released with a tilt flag.
Test12 consists of initial/terminal cards from211/213/215/217, generated195
endpoints from211/213, one blank and one exact duplicate of211 initial.
All originating episodes remain grouped. The researcher knows old outcomes;
this is a prompt holdout for this new frozen judge, not a fresh population study.

Freeze the prompt and pack hashes before inference. On clear real references
require>=90% correct stage agreement (abstentions count as misses),>=80% definite
coverage, zero false released, all released positives recognized, valid output,
blank abstention and duplicate consistency. Check blank inputs in the wrapper
and record that the model was not invoked; this is not model skill evidence.
No pass from answering everything unclear. Do not require a simulator height
proxy to be visually classifiable.

Prepare one six-card human review, hiding all model outputs: two saved actual
212/195,196 plan endpoints (potential clear holding), generated211/195 and
213/195 (test domain), generated210/195 and212/195 (usefulness domain).
The user may answer unclear. Preserve answers and notes separately. Full working
qualification requires two human-confirmed held/moving actual cards and at
least two judgeable generated cards with>=90% agreement and>=80% coverage;
human-ambiguous generated cards must elicit abstention. Missing human labels
leave these scopes pending. Real-control passage alone may unlock the bounded
24-card descriptive plan check, not full research attribution.

Report within-origin score spread, ties and fallback, and first-plan versus
judge-selected native600 continuation utility. Reuse all repetitions of the
selected plan. Physical outcome is never a generated-image content label.
If short predictions are uniformly scored, report the lack of useful ranking;
do not allocate another experiment just because the runtime works.

Strongest objections: real-video training may not transfer to simulated images
or this multi-view adaptation; progress is not eventual utility; exact hand
withdrawal and support can remain hidden; only a few originating episodes and
one reviewer are available; native success does not test uprightness/stability;
and a nonconstant score is not proof of a better decision. A pass grants only
provisional, task/interface-specific assistance with human spot-checks in a
separately bounded pilot. It does not certify a general judge or a new method.

## Prospective input-format amendment after the failed image screen

The first8 requests failed the real controls0/4. Preserve that grade and keep
the12-test/24-plan stages locked. The user requested a quick working judge;
one2-request video-token compatibility check is a bounded implementation
correction within the original44-request ceiling, not a new model sweep.
[Probe freeze](../configs/roboreward-format-probe-2026-11-10.json) predates its
answers. Reuse the same224 RGBs, repeat each frame twice and present the three
views as three static clips. No temporal evidence is added. The task/rubric
are unchanged; only the media description/tokens change. Test initial210 and
released212 under a300s owned GPU cap. Both must be correct. Stop permanently
for this cycle if either fails; a two-case pass alone never qualifies the judge.
No published rollout-video reproduction or numerical parity is claimed.
