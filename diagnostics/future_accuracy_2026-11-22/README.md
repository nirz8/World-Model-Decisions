# More accurate saved futures: score direction and plan choice

**In the one saved situation with different plan success rates, more accurate future evidence strengthens the preference for the better plan. It does not improve completion, because the scorer already selected that plan.**

All 74 value-only calls completed on saved origins 210–213. No new task trials, action proposals, future generations, judges, weights or training. New collection and the old release comparison remain paused. This allocation is closed.

[Pre-run protocol](../../docs/FUTURE_ACCURACY_2026-11-22.md) · [full scores, metrics and independent audit](evidence/final-report.json) · [job closure](evidence/closing.json).

## The controlled comparison

A/B are archived plans 5/20. Keep the current situation, instruction, candidate commands, scoring model, V20 computation and matched scoring seeds fixed. Compare the saved F20 prediction, that same prediction decoded/reencoded, and the real saved future after the candidate’s 32 commands. Both reencoded conditions use the same encoder and legal images/robot state. Only future input changes. The primary comparison is reencoded prediction versus reencoded reality; native versus reencoded prediction measures the encoding effect.

This is the older grasp-decision bank, with Cosmos's conditional learned value scorer. It is separate from the recent mug-release heuristic experiment. No full-policy action-generation mechanism is tested here.

## What happened in the informative case

At 210, A completed 1/3 archived continuations and B 3/3. Both plans were evaluated with three paired scoring repeats. These repeats are not three independent situations.

| Evidence | Mean score A | Mean score B | Gap favoring B | Chosen |
| --- | ---: | ---: | ---: | --- |
|Saved prediction|0.2275121|0.2277474|0.0002353|B|
|Same prediction, reencoded|0.2284260|0.2286591|0.0002331|B|
|Saved real future, reencoded|0.2194679|0.2203660|0.0008981|B|

The correct mean gap grows **3.85×**, by 0.0006650. Each of the three paired repeats moves the gap in the correct direction. Both absolute scores decrease; A decreases more. Correct ranking concerns the difference between plans, not whether every score rises. Scores are uncalibrated discounted-return readouts, not success probabilities or confidence levels.

| Paired scoring seed | Reencoded-prediction gap | Real-future gap | Change |
| --- | ---: | ---: | ---: |
|405|0.0003022|0.0008184|+0.0005161|
|406|0.0001790|0.0010464|+0.0008674|
|407|0.0002180|0.0008296|+0.0006116|

The predicted and real evidence differ visibly, particularly in the wrist view. These pictures show the short future at 128, not the final task outcome.

![Saved prediction and actual short future at 210](evidence/case210-saved-evidence.png)

## Was the supplied future actually more accurate?

Measure the decoded evidence against the archived real endpoint, including the residual distortion from the encoder. The table summarizes all 24 candidate/sample entries, and the counts below report how many improve. This is an accuracy measurement, not proof that the score used the task-relevant feature.

| Evidence | Mean image error (0–1) | Mean hand-position error |
| --- | ---: | ---: |
|Saved prediction|0.04953|40.91 mm|
|Same prediction, reencoded|0.05358|42.14 mm|
|Saved real future, reencoded|0.01156|4.25 mm|

Actual improves over bridge in 24/24 image-error comparisons and 24/24 hand-error comparisons.
At 210, same prediction, reencoded: image MAE 0.05543, hand error 28.83 mm. At 210, saved real future, reencoded: image MAE 0.01198, hand error 2.11 mm. 

![Accuracy and ranking](evidence/accuracy-and-ranking.png)

## Did it select better plans?

| Evidence |210|211|212|213| Cached successes |
| --- | --- | --- | --- | --- | ---: |
|Saved prediction|B|A|A|B|6/12|
|Same prediction, reencoded|B|A|A|B|6/12|
|Saved real future, reencoded|B|B|A|B|6/12|

Only 210 distinguishes plan outcomes. At 211/213 both plans failed all three saved continuations; at 212 both succeeded all three. Changes there cannot improve this measured utility. Fixed B and the best available candidate per situation both attain 6/12; fixed A 4/12 and uniform random selection 5/12 in expectation. All three mean-score selectors attain 6/12. There is no remaining mean-choice headroom in this bank. Single-readout choices and all raw scores remain in the report, without treating readouts as independent cases.

## Conclusion and limits

The previous swap test established sensitivity. This check adds **directional evidence**: improving the supplied short future strengthens the correct preference in the only outcome-informative saved start, under the same action format and encoding. The small native→bridge change at 210 cannot explain the much larger bridge→actual margin increase.

This does not show that a learned improved predictor yields more completed tasks. The replacement uses recorded reality in hindsight; there is one informative development start, only three continuation outcomes per plan, and no improvement in selected utility. Real short endpoints may not determine later completion under a feedback continuation. The value model's discounted-return target also differs from binary completion. Do not claim a general predictor improvement, reliable physical semantics, joint-policy action causality, or fresh performance benefit.

The next meaningful choice-gain test needs independent situations where candidates have different outcomes and the baseline selector sometimes chooses the worse one. This result supports continuing that research question, but adding more repeats of this already-correct mean choice cannot establish such a gain. No new run is allocated by this recommendation.

## Verification and closure

All 74 value inputs, output conditioning and scalar readouts pass independent CPU checks. All 24 archived full-output/value baselines reproduce exactly; 2 repeated actual-evidence scores also match exactly. All eight context replays and 24 physical command decodes pass the native runtime checks. Matched codec construction, unchanged current/action/value-placeholder frames and injected proprio are checked; no outcome labels enter model mounts.

Frozen source: 66 files, input: 90 files, lineage: 51 entries and 19 earlier result reports remain unchanged. Four model jobs used 1931.54 GPU-job seconds of 3600; coordinator 1011.75 s of 4200. All five owned jobs succeeded and are terminal. Each GPU admission recorded three consecutive quiet checks. No retries or replacement cases. 164 existing unit checks and 3 new decision-accounting checks passed.

The initial CPU audit incorrectly required the unconditioned value placeholder to match across different samples. All 16 differences were confined to that slot, which the protocol preserves from each archived recipient. The corrected audit requires identical actual conditional frames 0–9 across repeats and independently verifies each placeholder against its own archive. No inference, input or result changed. [Audit correction record](evidence/audit-assertion-note.json).

GPUs 2/3 closed at 0 MiB/0% with no compute applications listed.

Raw arrays and frozen source are retained locally and on DGX under `outputs/future_accuracy_2026-11-22`. Nothing was pushed. Collection remains paused, with no automatic follow-up.
