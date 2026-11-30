# Saved-future scorer sensitivity, 16 November 2026

User authorization: verify that changing predicted future inputs changes scoring and choice using saved cases, before collecting more experiments. This is a new, bounded offline inference allocation. All simulator collection, training and the old release comparison remain paused. No prior allocation is reopened.

## Question and fixed panel

Does the conditional Cosmos value scorer respond to its supplied future, and can that response change the selected candidate? Use all four archived CoffeeSetupMug origins 210–213, plans 5/20, decision 96 and nominal future 128. These are development cases, not fresh efficacy evidence. Only 210 has different measured continuation success between plans. Use the command-only action format and corresponding F20 predictions already saved by the action-encoding screen. This removes the earlier raw-versus-retiled action-format difference.

For each origin and each paired repeat (future seeds 305–307, value seeds 405–407), score both fixed candidate actions with:

1. Their own saved future (exact baseline replay).
2. The other candidate's entire future (robot state and three camera latent slots).
3. The other candidate's future images only.
4. The other candidate's future robot state only.

Only latent slots 6–9 may change: proprio 6 and cameras 7–9. Keep the recipient current observation, instruction, action slot 5, value placeholder 10, conditional mask, scoring seed and V20 computation fixed. Reconstruct the official context with the archived proposal returned at the generation hook; this runs its condition builder but no new proposal denoising. Verify decoded commands bit-identical to their archived commands before any value query. Verify that current conditioning is equal across the paired plans. The actual checkpoint, installed BF16 runtime and source patch remain unchanged.

The whole-future swap supplies a complete 2-action × 2-future table. In addition to matched versus swapped selection, calculate the choices when both candidates receive the same saved future. Image-only and proprio-only hybrids locate sensitivity; they are deliberately inconsistent inputs, not valid physical forecasts or improved predictors. Do not interpret rejection of a mismatched future as failure to use it.

## Measurements and interpretation fixed before new scores

- Publish every raw score, paired score delta, plan20-minus-plan5 margin, mean-over-three choice and per-seed choice. Exact ties choose plan5. Report numerical nonzero deltas and deltas above 1e-6 separately; the latter is a numerical reporting threshold, not a calibrated utility threshold.
- Compare each own-future replay against its saved score and full latent output, requiring exact equality. Repeat plan5/own/repeat0 exactly once at origins210 and211 as additional deterministic controls. Stop on integrity failure; preserve it, no automatic retry or case replacement.
- Reconstruct all inputs independently on CPU and audit full conditional prefix/future preservation, donor identity, allowed changed slots and scalar value readout. Preserve hashes of old result reports, input bundles and old traces.
- Analyze whole-future effects at each fixed action and action effects at each fixed future. A choice flip demonstrates sensitivity of this external fixed-candidate selector, not causal dependence of the jointly generated policy action or useful semantic reasoning. Unchanged choices with changed scores are distinguished from unchanged scores.
- Join unchanged cached native600-action outcomes only after scoring, outside model mounts. Mismatched-input selected success is descriptive counterfactual selection on this bank, not an attainable improvement or deployable policy.
- Recompute existing F1/F20 and grasp predicted/reencoded/actual score contrasts separately as historical supporting evidence, not new independent experiments. Do not pool their statistics with this test.

## Bounded execution

96 V20 calls (4 origins × 2 actions × 3 repeats × 4 conditions) plus 2 exact controls, maximum98. Zero new future generations, proposals, simulator steps, judge calls, weights, downloads or training. Four model jobs capped900s each /3600 GPU-job seconds total; coordinator capped4200s. Fixed origin/GPU mapping210/212→2,211/213→3, two waves, only freshly idle nonexcluded GPUs with exclusive project locks. No clearing other users' work. Existing Singularity container with network disabled and read-only legal inputs. Source and input inventories frozen before launch. Output cap512MiB. tmux socketwmd, sessionwmd-fs01-coordinator, per-call request/trace/NPZ and durable stage completion files, PAUSE flag checked between stages. No follow-up sweep or further experiment allocation.

## Strongest objections

The two futures may be similar, and margins may be small. A weak response does not establish general future blindness. Mismatch can be out of distribution and may trigger action/future consistency effects. Full-state sensitivity is not necessarily image sensitivity. These development plans cannot establish improved success on new states, and the native scorer's discounted-return target differs from binary completion. The latest three-plan mug-release experiment used a physical-state heuristic, not this native learned scorer. Keep those mechanisms separate.

## Preserved idle-admission stop, completion of an unlaunched slot

The first wave completed50 calls with all baseline replays exact. The recorded GPU2 post-job snapshot was0MiB/100% utilization. The immediate second-wave212 admission failed the unchanged idle predicate before creating an output directory, job, or request.213 admitted and continues. Preserve the original coordinator failure. Later three independent quiet snapshots show GPU2 at0MiB/0% with no process. This is consistent with recent-work utilization telemetry, not proof of another process or a model failure.

Complete only the original unlaunched212 slot under unchanged source01, inputs, GPU2 assignment, seeds and24-call allowance. Use one bounded tmux wrapperfs01-unlaunched-e212,950s at most and within the original4200s coordinator deadline, with the original fresh idle check still enforced. No failed experimental call or case is repeated, no additional case or generation is allocated, and no result is replaced. Preserve the original admission error and all logs. If this single attempt cannot admit or execute, stop with212unavailable. Other closed allocations remain untouched.
