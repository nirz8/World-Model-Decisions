# Completed coffee grasp comparison

**All 48 branches are complete and independently audited: 13 successes, 35 failures, no unknown or invalid outcomes.** The main comparison has 10 successes in 36 runs; the 12 feedback controls have 3 successes. Collection finished on 10 November 2026. [Frozen protocol](../../docs/COFFEE_PLAN_COMPARISON_2026-11-09.md), [small audited evidence](evidence/completed-comparison.json), [terminal and earlier-bank checks](evidence/terminal-status.json).

The useful finding is a difference between grasping and finishing the task. At start 210, the original plan grasps the mug in all three fixed replays. Only one continuation completes the task; the other two reach the placement area, then tip the mug onto the counter before the hand withdraws. The alternative plans miss the initial grasp. We now have a concrete physical distinction between plans, but only weak evidence of a final-success ranking advantage and no demonstrated scoring repair.

## Outcomes and choice opportunity

Four inspected development starts, 210–213, share kitchen layout/style 1/1. Replay each original 96-command prefix, then compare three joint action/image/value plans over three continuation streams. Main runs execute all 32 commands before observing again. Controls execute only the original plan's first 16 commands. Native success by 600 commands, including placement and hand withdrawal, remains the utility. Starts were chosen using earlier outcomes; this is not a holdout or population sample.

| Start | Original plan 195, 32 commands | Plan 196, 32 commands | Plan 197, 32 commands | Original plan, 16-command feedback |
|---|---:|---:|---:|---:|
|210|1/3|0/3|0/3|0/3|
|211|0/3|0/3|0/3|0/3|
|212|3/3|3/3|3/3|3/3|
|213|0/3|0/3|0/3|0/3|

Counts use the three specified continuation seeds; there are four originating states, not 48 independent states. Only 210 has differing observed candidate success means. Its single success does not establish a reliable success probability. No alternative beats retaining the original plan. [Outcome figure](../../outputs/coffee_plan_final_2026-11-09/grasp-01/plan-outcomes.png).

On the four-state panel, keeping the first plan gives 4/12 successes across the continuation streams; hypothetical native-value ranking gives 3/12; uniform selection has mean 10/36. The same-bank best-candidate reference and leave-one-continuation-out rule both match the first plan at 4/12. Their gain over the first-plan reference is zero. In 210, native ranking chooses failed plan 197 over plan 195 by only 0.00004095 in raw value. These values are not established calibrated success probabilities. The ordinary direct policy does not rerank this three-plan bank, so that hypothetical ranking did not cause its original failures. [Selection summary](evidence/selection-summary.json).

## What the matched pictures establish

All 24 corrected anonymous cards were judged before new outcomes or private item mappings were opened. First unlock: 10 November, 00:03:23 UTC. Judgment hashes remain unchanged. The reviewer knew earlier baselines and saw operational timing; these are exploratory assistant-vision annotations, not an independent blind study. [Fixed judgments and transfer provenance](evidence/assistant-judgments.json).

Predicted cards: 3 left, 9 unclear. Actual cards: 6 left, 6 unclear. None was confidently labeled carried. Predicted evidence resolves one of four candidate sets; actual evidence resolves two. Every resolved set is tied, and all other sets use the first-plan fallback. Both visual rules therefore match the first-plan result without demonstrating visual selection skill. Only three predicted/actual event pairs are jointly judgeable; all are the same all-left case. That is limited coverage, not evidence of general forecast accuracy.

Some actual 212 pictures were judged unclear despite measured lifts of 8–12 cm. Preserve those abstentions. This finite judge is not a validated test of information sufficiency: its failure cannot establish that useful information is absent from the pictures or other model representations. No predictor-versus-scorer attribution or learned repair is established.

Official CPU functions apply evaluation JPEG95 and the 212-center-crop/224-resize geometry to current and actual views. Decoded predictions are untouched. Initial raw-domain 210 cards and preliminary labels are preserved but excluded. A failed CPU helper and a later report-script variable error are both archived; neither caused a repeated experiment or changed a judgment. No independent visual service or human scores were invented. An optional [public human review](../../outputs/coffee_plan_final_2026-11-09/grasp-01/human-review/review.html) and [ZIP](../../outputs/coffee_plan_final_2026-11-09/grasp-01/human-review.zip) contain no private key, outcomes, values or assistant ratings.

## Concrete later failure

All three 210/195 replays have identical recorded physics and nonimage state at 128. They grasp at 118, lift about 14 cm, and enter placement tolerance around 194–196. Stream 195 succeeds at 260. Streams 196/197 remain within placement tolerance through 268/256, respectively, but lose it before the required hand withdrawal. Their maximum hand distances while inside placement tolerance are only 7.31/7.27 cm; native success requires more than 25 cm. Saved image sequences and traces agree that the mug tips onto the counter. The precise contact-force cause remains unresolved.

The short forecast ends at 128, before this release/withdrawal failure. A grasp proxy alone cannot serve as a terminal-success label. This does not prove a short future cannot inform expected success under the declared continuation. It shows why a validated outcome evaluator and continuation contract matter. [Placement traces](../../outputs/coffee_plan_final_2026-11-09/grasp-01/origin210-placement-traces.png), [successful sequence](../../outputs/coffee_plan_interim_2026-11-09/placement-analysis/origin210-plan195-stream195.png), [failed sequence](../../outputs/coffee_plan_interim_2026-11-09/placement-analysis/origin210-plan195-stream196.png), [second failed sequence](../../outputs/coffee_plan_interim_2026-11-09/placement-analysis/origin210-plan195-stream197.png).

The earlier microwave controls benefited from 16-command feedback. Here, finishing plan 195's 32 commands achieves a grasp that its 16-command control misses. These inspected cases do not justify a universal feedback-frequency rule or a new-method claim.

## Integrity, sensitivity and execution

Execution source: `e64060aaeead984ad4e4061c77533a55d2219ceb`. Coordinator `coffee-plans-20261109-01` succeeded at 00:59:25 UTC, using 14,433.53/25,200 seconds and 1,178/1,460 new queries. Only eight new alternatives were generated. All 64 GPU workers, coordinator, exporter and local follower are terminal; selected GPUs 1/2 were idle at the closing check. No allocation remains active.

Independent audits verify all 48 slots, 384 unique source-prefix array commands, 4,608 replayed prefix commands and 19,663 post-decision source-array commands: 24,271 executed commands total. All 36 nominal 32-command futures are available. All 96 reset/decision checks have exact nonimage/proprio and zero recorded physics difference. All 48 decision-96 images are exact; 47/48 reset images are exact, with the remaining reset differing by two channel values of one level under the unchanged admission allowance. Private reference compression, hashes and the 246,452,132-byte storage inventory pass. The export is 527,627,419 bytes, hash `35c78a9cae52320879e8df1c9c8405b10a0eb9cef828ad34deeb8cc372664856`. 62 CPU checks passed before launch; execution code stayed frozen.

All 36 fixed-plan endpoints match their repeat-0 physics and full nonimage state exactly. Three endpoint images differ by two colour-channel values, each by one level; the other comparisons are exact. Earlier ordinary-feedback outcomes reproduce in all four original-seed controls, and complete command sequences match in 211/212. Controls 210/213 first differ in raw images at 480/544 by 3/2 channel values of one level, with exact proprioception, then differ in commands from 481/545. In 211 a one-channel difference at 528 leaves commands unchanged. These are observed coincidences, not a controlled perturbation or a proof of cause; processed model inputs were not retained. Do not claim bit-exact full trajectories or that rendering variation always cancels. [Endpoint-state audit](evidence/endpoint-state-sensitivity.json), [control-source sensitivity](evidence/control-source-sensitivity.json).

The completed 78-, 36-, 24- and 8-trial bank result hashes are unchanged. No new state, replacement, retry, training or utility change was used. No public push was made. Full raw evidence stays ignored under `outputs/`; small summaries are versioned.

## Research decision

Retain this as a development case for grasp, release and continuation effects. Before fitting a scorer, validate the evaluator on actual positive/negative controls and establish candidate choices that improve over simply retaining the first plan. A future scoring target must address completed-task success under the declared continuation, rather than silently substitute a grasp event. Strong ordinary scoring and direct history/action outcome baselines remain required. Four selected states and one successful mixed-case continuation do not support a general repair or novelty claim. No further collection is allocated automatically.
