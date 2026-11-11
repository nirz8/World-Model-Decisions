# Completed outcome-measured coffee plan comparison

**We now have one observed better alternative to the standard first plan.**
At start210, the twenty-step plan completes the native task3/3 times versus1/3
for the archived five-step plan, under the three fixed continuation streams.
The other starts are unchanged:2110/3,2123/3 and2130/3 under both plans.
Across the four inspected starts: **6/12 new successes versus4/12 cached**,
zero unknown/invalid trials. No visual-judge qualification or inference was used.

[Protocol](../../docs/COFFEE_SAMPLING_COMPARISON_2026-11-11.md),
[complete report](../../outputs/coffee_sampling_final_2026-11-11/README.md),
[outcome figure](evidence/outcomes.png),
[actual terminal examples](../../outputs/coffee_sampling_final_2026-11-11/actual-terminal-examples.png),
[small measured summary](evidence/final-report.json).

## Fixed test and result

The user's11 November "Ok, run it" authorized a bounded alternative-plan test
using actual task outcomes. The source-level hypothesis was that increasing
joint diffusion from the official five-step default to twenty steps could alter
contact-sensitive plans. Source and protocol were frozen at private commit
**d1b382b** before any new inference. Same checkpoint, instruction, legal96
observation, seed195,32-command commitment and subsequent five-step/16-command
feedback settings. Four exact default regenerations, four endpoint-only replay
controls, four new joint plans and twelve new full-task rollouts; no replacements.
The twelve archived full32 first-plan outcomes stay immutable, source result
SHA d9b7ea946bd20f748a0a07e598e4baf94a06bad5425536e4afd303b36d4bd4a6.

| Start | Standard5, cached | Twenty20, new | Native-value choice fixed before outcomes |
|---|---:|---:|---:|
|210|1/3|3/3|20|
|211|0/3|0/3|5|
|212|3/3|3/3|20|
|213|0/3|0/3|20|

First-plan mean success0.333; always choose the20-step first plan0.500;
pre-frozen native-value argmax0.500; uniform over two0.417; optimistic same-bank
best0.500; leave-one-continuation-out0.500. Thus native value selects the useful
new alternative at210, but supplies **no measured gain over simply choosing
twenty steps here**. Values are raw joint model outputs, not calibrated success
probabilities. The direct policy itself does not rerank these two plans; this is
a hypothetical deployable selector evaluated on the shared bank.

Only one of four candidate sets has differing observed native success means.
The grouped descriptive bootstrap for twenty-minus-first is+0.167 with an
interval[0,0.500], conditional on these four selected origins. It is not a
population reliability claim; three fixed continuations do not identify an
exact success probability. Leave-one-stream-out is not held-out-state validation.
No image-quality or predictor-versus-scorer attribution follows from this result.

## Physical observations and the utility limit

At210, all three twenty-step128 endpoints have exact physics, nonimage and legal
image equality across repeats. Both five/twenty plans have the same coarse grasp
proxy at128 and lift the mug about15mm; height differs by only0.2mm and the recorded
gripper-object distance by about1.3mm. Coarse grasp recognition alone would not
explain the later outcome difference. These measurements do not prove the RGB
forecasts lack useful information or locate a causal contact-force defect.

The old210 streams196/197 end with the mug roughly90 degrees from its initial
upright pose; the new210 successes finish within0.2 degrees. This supports a
physical distinction, independent of a picture judge. The stronger claim that
extra sampling repaired a particular grip/contact mechanism remains untested.

**Quality tradeoff at212:** old native-positive terminal tilts6.3–7.7 degrees;
new native-positive terminal tilts22.1–24.8 degrees. These are post-outcome
quaternion diagnostics at first native completion, not newly imposed failure
labels. Actual images were inspected after outcomes as illustrations, not as
independent blind judgments. Uprightness and post-release settling/stability are
not part of the native predicate and were not measured after the stop point.
Keep native success and this quality concern separate, as with earlier214.
No objective was changed after seeing results.

## Integrity, bounds and cost

The independent host audit and local NumPy audit pass. All **4,135 postdecision
commands** match their immutable candidate arrays; all four96-command source
prefixes are independently checked against their six original action chunks.
All **36** reset/decision/technical128 admission checks are recomputed from
saved raw bundles and compressed private snapshots, equal the recorded checks,
and have zero physics delta. All four baseline endpoint images are exact.
All twelve twenty-step endpoints also have exact physics/nonimage/legal image
repeatability across the three continuation streams; these endpoint comparisons
are descriptive checks, not a new post-outcome exclusion rule.

239/368 model calls:4 default checks,4 twenty-step proposals,231 standard
continuations. Joint denoising steps total1255. Model inference times:36.56s
compatibility,94.37s alternatives,2089.60s continuation. Coordinator3303.49s
(~55min), within9000s. Maximum model allocation9,673,700,352 bytes. Eight-step
proposal-call count does not imply equal computation: one twenty-step proposal
uses4× the denoising steps; choosing between5/20 requires25 rather than5 steps.
This is not a matched-compute comparison or a real-time robot latency test.

All21 owned GPU workers, coordinator and export succeeded; the used GPUs1/2
are idle at closing. All eight earlier result hashes (78-bank blocks,36 contact,
24 replanning,8 coffee qualification and48 coffee branches) are unchanged.
No new states, models, downloads, training, physical actuation or visual-judge
calls. The98-test CPU suite passed before launch; local postcollection source-
array, outcome/clock, snapshot-compression, state and closing checks also pass.

Two local export-watcher setup failures are preserved:01 could not access tmux
inside its sandbox;02 could not use SSH from restricted networking and was
interrupted.03 ran with the approved SSH access and completed export plus the
independent array audit. These are monitoring failures, not rerun science
trials or GPU errors. The DGX coordinator was never restarted.

## What this supports next

The candidate bank now has an observed choice better than the first plan, so
we can study actual decision effects without a general visual judge as the
reference. This is a development diagnostic on inspected states using archived
full-task baselines; fresh baseline regeneration/endpoint replays reduce transport
concerns but do not establish fresh full-trajectory baseline outcomes. Native
software equivalence remains a working assumption.

Twenty steps change **actions, predicted futures and values together**. This
comparison cannot establish that better prediction caused the gain. A next
prospective design should confirm paired effects and hold candidate actions
fixed while varying forecast/value evaluation, after auditing the released
conditioning interface. Preserve the ordinary always-twenty baseline and the
separate upright/stability issue. No new method, full-policy improvement,
generalization or paper claim is endorsed, and no further GPU collection or
automatic sampler/state sweep is allocated by this completed batch.

Small evidence: [independent array audit](evidence/independent-array-audit.json),
[state recomputation](evidence/independent-state-audit.json),
[frozen plans and values](evidence/frozen-plans-and-selectors.json),
[orientation](evidence/orientation-diagnostic.json),
[execution metadata](evidence/run-metadata.json),
[local watcher status](evidence/local-followers.json).
Full verified132,261,642-byte archive and matched actual/predicted32 views remain
under the ignored local/DGX outputs paths. Read-only finalization, state,
orientation and physical inspection helpers in this directory document the
post-outcome analyses; they do not launch simulations or model inference.
