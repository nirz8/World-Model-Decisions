# Saved actual-future direction check, 22 November 2026

The user authorizes checking whether more accurate futures move scores in the right direction and help choose better plans using saved cases. New task collection remains paused. This is one new bounded offline value-inference allocation; no closed allocation is reopened.

## Frozen question and panel

Use all four development origins210–213, plans5/20 at decision96, saved F20 command-only future samples305/306/307 at128, fixed V20 value seeds405/406/407. Each origin has two actions with identical conditioning and three archived continuation outcomes. Only210 distinguishes native success: plan5=1/3, plan20=3/3.211/213 both0/3,212 both3/3. Current mean selection already attains6/12, the bank ceiling; this test cannot improve that baseline's mean success. No new states, actions, future generations or task trials.

Conditions at fixed current observation, instruction, command-only action, value placeholder, seed and scorer:

1. Native cached predicted latent, exact replay of archived value input/output.
2. Bridge: decode the same prediction and reencode its images and robot proprio through the established endpoint encoder.
3. Actual: saved real128 images and legal9D robot proprio, through that same encoder.

Only future slots6–9 may change. The primary contrast is bridge→actual. Native→bridge measures representation effects, and native→actual is secondary. Use canonical actual RGB (official flip/JPEG95/crop/resize, previously frozen), no object pose, contact, simulator flags or task outcomes in the model mount. Decode all constructed inputs and measure actual image and robot-position error; an accuracy benefit must be measured, not presumed. Use all24 candidate/sample entries. Exact-tie selector chooses plan5.

## Outcomes fixed before new inference

Report every score, three paired plan20-minus-plan5 margins per origin, mean margins, and seedwise and mean choices. At210, positive margin favors the empirically better plan. Primary directional outcome is change in mean margin bridge→actual; positive strengthens correct preference, negative weakens it. Also show all three paired changes; these are computational repeats of one origin, not independent research cases. A larger correct margin alone is not a success improvement. No numerical threshold is promoted as a calibrated probability difference.

Join unchanged archived native600-action success labels only in CPU analysis after scoring. Report selected success and regret relative to same-bank ceiling, fixed5/fixed20 and uniform baselines. Preserve utility-tied origins rather than attributing useful flips there. No population significance test on one informative origin. Scores are discounted-return readouts, not success probabilities; binary utility/continuation mismatch and32-step horizon remain explicit limitations. This is hindsight evidence substitution, not a learned predictor upgrade, and tests conditional candidate scoring, not internal joint-policy action causality. Even real128 images may not reveal later outcome under stochastic continuation.

## Integrity and allocation

24 native replay calls +24 bridge +24 actual +2 exact actual repeats (210/211 plan5 repeat0):74 V20 calls maximum. Each origin admits all6 native output latents and scalar values exactly before altered evidence. Official context is reconstructed using cached proposal return, zero new denoising proposals. Native commands must decode bit-identically; cached prediction images/readout must reproduce exactly. Identical video encode repeat must be exact; changed future must preserve encoded past. Save every request, input/output latent, evidence latent/images and context. Independently audit inputs, prefix/action preservation, encoded camera slots/proprio injection, scalar readout, hashes and exact controls.

Four model jobs≤900s/3600 total GPU-job seconds; coordinator≤4200s, two waves210/211 then212/213, fixed GPUs2/3 respectively. GPU admission holds project lock and requires three consecutive quiet checks (memory≤512MiB,util0,no processes,nonexcluded); at most12 checks at5s spacing. tmux wmd-fa01-coordinator, durable per-call records, PAUSE checked between waves. Read-only frozen source and legal inputs, offline existing BF16 runtime, network-disabled container. Output≤1GiB. Stop on integrity/runtime failure, preserve all failures; no retries, replacement, sweep, new weights, downloads, training or judge calls. No follow-up allocation. Old release comparison and all collection remain paused.
