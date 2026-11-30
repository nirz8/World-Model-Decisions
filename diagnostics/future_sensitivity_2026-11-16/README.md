# Saved-future scorer sensitivity, 16 November 2026

**Yes: changing only the predicted future changes the learned scorer, and can change its selected plan.** The input is connected and has a measurable effect. This check does not establish that the score changes reflect correct physical reasoning or improve task completion.

We completed98 value-only calls on four saved CoffeeSetupMug starting situations. There were no new task trials, future generations, action proposals, judges, weights or training. All four original case slots completed. Collection remains paused.

[Protocol and preserved admission stop](../../docs/FUTURE_INPUT_SENSITIVITY_2026-11-16.md) · [full measured results and independent audit](evidence/final-report.json) · [completed job inventory](evidence/closing.json).

## What we changed

For each saved situation, keep the current observation, instruction and the two candidate action plans fixed. Give each candidate its own predicted future, the other candidate's whole future, only the other candidate's predicted images, or only its predicted robot state. The scoring model, V20 computation and paired seeds stay fixed. We use the same command-only action representation throughout.

These are the older saved grasp decisions210–213. This is Cosmos's native conditional learned value scorer, not the hand-written physical score used in the recent inward-release study. Both current action and future are visible to this scorer. The experiment tests the external choice among fixed plans, not how the original jointly generated policy action depends internally on future representations.

## Main result

A and B denote archived plans5 and20, originally proposed with different joint sampling budgets. Each reported choice maximizes the mean of three matched future/value sample pairs; exact ties choose A.

| Future input | Case210 | Case211 | Case212 | Case213 | Saved completion count |
| --- | --- | --- | --- | --- | ---: |
| Own predicted future | B | A | A | B |6/12|
| Swap whole future | B | A | **B** | B |6/12|
| Swap future images only | B | A | **B** | B |6/12|
| Swap predicted robot state only | B | A | **B** | B |6/12|
| Give both actions future A | B | A | B | B |6/12|
| Give both actions future B | B | A | B | B |6/12|

Case212 changes its mean-score choice under every swap, including image-only. Both plans there already succeed3/3, so the change cannot improve its measured completion. Its original mean margin is only2.50e-6 in favor of A. The whole-future swap produces a2.47e-4 margin in favor of B. These are uncalibrated discounted-value outputs, not confidence or success probabilities.

Case210 is the only start with differing measured plan utility: A succeeds1/3, B3/3. Its mean selector keeps B in every condition, but individual matched sample choices respond: own futures choose B/B/B, whole swaps A/B/B, image-only swaps A/B/A. Swapping futures can therefore affect a consequential individual decision even though the mean rule stays unchanged. These deliberately mismatched inputs are not proposed predictor improvements.

| Intervention | Nonzero paired score changes | Above numerical1e-6 | Mean absolute score change | Mean-choice changes | Individual sample-choice changes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Whole future |24/24|24/24|0.0001567|1/4|5/12|
| Images only |24/24|23/24|0.0001053|1/4|5/12|
| Robot state only |24/24|23/24|0.0000704|1/4|3/12|

The1e-6 threshold distinguishes numerical scale only; it is not a practical-utility gate. Four originating situations are the experimental units. Three sample pairs per situation do not create twelve independent situations.

## What this tells us

The simple explanation that the conditional scorer ignores its future input is inconsistent with these measurements. The image channel itself affects scores and at least one mean choice; sensitivity is not confined to numeric robot state.

The score also retains action-dependent preferences when both candidates receive the same future. In cases210,211 and213 those preferences survive both whole-future swaps on average. At212 the original action and future contributions nearly cancel, and changing the future reverses the ranking. This describes the measured local response; it does not identify which physical feature the network recognized.

![Two actions crossed with two supplied futures](evidence/score-cross.png)

An important limit is that these paired predictions are very similar: average whole-image MAE between them is0.00168–0.00224 on a0–1 scale, and predicted hand positions differ0.71–1.27mm by origin. These are differences between predictions, not errors against reality or contact-semantic validation. [Pair measurements](evidence/prediction-pair-differences.json). An unchanged selection under such a swap cannot establish general insensitivity to clearly different futures.

The next unresolved question is whether the scorer changes its preference in the **correct direction when task-relevant future evidence becomes more accurate**. This test only establishes the connection. A stronger saved-data semantic control should distinguish clearly different actual consequences, hold the action interface fixed and test direction rather than merely count flips. It must acknowledge that a short actual endpoint need not determine a much later completion. No further calls, task collection or training are allocated by this report.

## Historical evidence rechecked separately

The old fixed-action F1/F20 comparison with fixed V20 changes the selected plan at212, again a3/3-versus3/3 tie. The old218–221 grasp comparison changes scores after replacing reencoded predictions with actual endpoint evidence, but retains the original plan at every start. Neither result is counted as a new independent experiment or pooled with these swaps. [Fixed-forecast recomputation](evidence/historical-fixed-forecast-recomputed.json), [actual-evidence recomputation](evidence/historical-actual-evidence-recomputed.json).

## Audit, scope and closure

Independent CPU reconstruction verifies all98 exact scorer inputs, donor identities, allowed slot changes, unchanged current/action conditioning, unchanged conditioned output frames, and scalar value readouts within1e-6. All24 own-future calls reproduce their archived full latent outputs exactly; two extra identical-input calls also match exactly. Runtime admission verifies all eight archived proposal contexts and24 normalized/physical command decodes. All98 calls are finite and accounted for. Source67files, input58files,28old trace/report lineage entries and18earlier result hashes pass unchanged.

Four model jobs used2106.56GPU-job seconds, below3600; all six owned jobs are terminal. The stopped original coordinator is preserved:212 initially failed the strict GPU idle admission before a job, request or output directory existed. The preceding GPU2 snapshot recorded0MiB but100% recent utilization. Three fresh quiet snapshots preceded completion of that original unlaunched slot, using unchanged source01, seeds, input and24-call allowance under a950s tmux wrapper and the original4200s overall allocation. No failed experimental result was retried or replaced. GPUs2/3 closed at0MiB/0%, with no compute apps listed.

One earlier transfer-order setup event also remains recorded: archive verification ran before upload completion and failed its SHA assertion before creating the run directory. The completed unchanged upload was then verified and extracted before any model job.164unit tests passed before launch. Frozen source and large arrays remain under ignored `outputs/future_sensitivity_2026-11-16` locally and on DGX. Nothing was pushed. The allocation is closed; no automatic follow-up or collection.
