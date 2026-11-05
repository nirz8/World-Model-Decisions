# DGX research-qualification pilot — 5 November 2026

**DGX executed full closed-loop policy episodes and paired candidate replays without the5090. The main E1 experiment remains unqualified: strict image repeatability still fails, and this candidate pair has no observed binary-success selection headroom.**

The user explicitly authorized this bounded development pilot. [Protocol](../../docs/DGX_RESEARCH_PILOT_2026-11-05.md) and [frozen configuration](../../configs/dgx-pilot-2026-11-05.json) precede outcomes. Checkpoint, native camera settings, task/layout and BF16 Torch reference profile are unchanged. Native TE equivalence is not established.

## Measured outcomes

All three competence episodes used `TurnOffMicrowave`, layout/style1/1, ten explicit settling steps, proposal seed195 per query,32 saved actions/forecast slots and16-action execution followed by reobservation. The limit was500 executed policy actions; success stopped execution immediately.

| Environment seed | Observed task outcome | Actions executed |
|---|---|---:|
|195|Success|381|
|196|No success by the declared limit|500|
|197|Success|296|

This is a three-case development panel, not an estimated population success rate or native-model reproduction. Seed196's initial camera image differed from its audit reference; its standalone competence observation remains measured, but it is not an identical-image paired comparison.

Origin197 was selected by the declared integrity audit before opening competence outcomes. Two frozen proposals were each executed twice from fresh processes, using the same continuation policy and random-stream convention. Each branch executed the original full32 commands, saved its corresponding realized observation, then replanned every16 commands until success/500 total actions.

| Candidate seed | Repeat0 | Repeat1 | Nominal32 observation |
|---|---|---|---|
|195|Success at296 actions|Success at296 actions|Available in both|
|196|Success at344 actions|Success at343 actions|Available in both|

Every candidate start matched all legal image/proprio fields and the declared controller/cache/RNG fields; initial physics maximum difference was0. Both candidates contain distinct actions. Native value was0.2190177441 for195 and0.2176195085 for196, selecting195 with the existing argmax control. Those values are not asserted to be calibrated success probabilities.

Repeat0's first-in-bank outcome tie selects195; its repeat1 succeeds, as does the alternative. **No binary-success benefit from selection is demonstrated in this pair.** Action counts are descriptive; utility was not changed to speed after observing results. Two deterministic-stream repeats at one originating state do not estimate expected utility or establish absence of opportunity elsewhere.

## Strict repeatability remains failed

Six fresh-process audits tested seeds195/196/197 twice each, native shadows retained. All declared physics/controller/RNG checks passed; camera views stayed distinct and the motion sentinel changed each view. Seed195 failed exact stationary rendering. Seed196 failed stationary rendering and initial right-image equality (12 channels, max1 level). Seed197 passed this initial audit.

Actual candidate actions exposed a remaining boundary: despite exact starts and frozen first32 commands, the two realized observations at32 do **not** match exactly across repeats.

- Candidate195:21 left,24 right and9 wrist channels differ, max1 level; recorded proprioception is exact.
- Candidate196:9 left-camera channels differ, max1 level; other views and recorded proprioception are exact.

The first continuation predictions also differ: maximum action-coordinate differences0.002268/0.002909 respectively. The earliest recorded difference is in RGB before those continuation queries. This is not a proven causal diagnosis: full privileged physics after the candidate32 boundary was not recorded. No image tolerance was relaxed and no behavioral equivalence threshold was inferred. The one-action terminal difference for candidate196 is retained.

All83 exported observation sets retain three distinct views, so the earlier three-view-collapse corruption was not detected here. That check does not qualify every rendering property. See [replay comparison](evidence/replay-comparison.json).

## Implementation, repair and checks

`scripts/run_dgx_pilot.py` coordinates separate resident-model and fresh-episode simulator Singularity workers through atomic immutable file messages. Model mounts contain legal observations, paired predictions and its own request/reply queue; simulator state and outcomes remain private. Arbitrary snapshot restoration is still unsupported.

Attempt01 completed competence, then stopped before any candidate action because the audit exporter mislabeled its legal bundle's seed as195 for every environment seed. Executed seed/arrays were correctly recorded. The preserved historical source and raw files were not edited. The single diagnosed repair derives a seed197 manifest with byte-identical observation NPZ, fixes future exports, and resumes only the candidate panel under02 IDs. Both regenerated proposal payloads and values match attempt01 exactly. Current audit analysis rejects mislabeled provenance; historical raw statistics are preserved with their original source version4466299 and explicit [repair provenance](evidence/metadata-repair.json).

All27 CPU tests pass. All19 job records are retained, including the failed first coordinator and its zero-action simulator outcome marked unknown. All2,456 policy/candidate action rows pass12-coordinate command, mobile-base suffix, action index, first-success stop and20Hz simulator-time checks; maximum timestamp error is3.53e-12s. Settling/audit sentinel commands are outside that action count. Model mount checks pass.

Competence used75 model queries, mean9.037s; resumed candidate testing used76, mean9.016s. The failed metadata attempt added two preserved proposal calls. Peak Torch allocation was9,673,700,352bytes per model process; this excludes non-Torch device overhead. Model phases used GPU2; simulator jobs used GPU1, two CPU cores each. Both devices returned to0MiB/0% with no listed compute processes. GPU0 remains excluded at100% utilization/0MiB, cause unresolved. No resets, FP32 retries, host package changes or other-user process termination occurred.

The5090 watcher expired on4 November without an idle window; no5090 GPU test was used for this pilot. Sealed-image conversion was not retried; the existing working deployment sufficed.

## Evidence and continuation

- [Outcome/timing summary](evidence/pilot-summary.json), [preserved attempt01](evidence/attempt1-summary.json).
- [Audit summary](evidence/audit-summary.json), [proposal diversity/native-value control](evidence/proposal-summary.json).
- [Metadata derivation](evidence/metadata-repair.json), [exact prediction repair control](evidence/prediction-repair-control.json).
- [Jobs, commands, isolation and post-run health](evidence/runtime-evidence.json), [expired5090 window](evidence/expired-5090-window.json).

Raw artifacts remain ignored on DGX under `/raid/users_data/nsassy/World-Model-Decisions/outputs/dgx_pilot_2026-11-05/pilot-01` and `pilot-02`, with worker/audit artifacts under `outputs/dgx_limits_2026-11-04` and authoritative job records under `outputs/jobs`. Local copies are under `outputs/dgx-pilot-2026-11-05/`. Recompute summaries/comparisons into **new** filenames; never reuse job IDs or overwrite historical runs. The current local summary/analysis code is in this directory; `collect_execution.py` ran as an identical ignored copy under DGX `outputs/pilot_analysis/`.

Next decide a bounded diagnosis of the candidate-boundary image variation, preserving strict failures and recording missing boundary physics explicitly. Native/reference validation on an idle5090 remains a separate gate. Do not promote `configs/qualification.json`, train a scorer on this one-origin all-success bank, expand tasks to manufacture headroom, or claim the research hypothesis has been tested.
