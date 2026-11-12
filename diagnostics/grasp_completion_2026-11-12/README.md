# Rim/handle full-task completion comparison: prepared, not launched

The user authorized this experiment on12 November2026. Local implementation and
checks are complete. **DGX SSH repeatedly times out; no new remote simulator or
model job has launched.** This is preparation, not a completion measurement.
[Fixed protocol](../../docs/GRASP_COMPLETION_2026-11-12.md),
[config](../../configs/grasp-completion-2026-11-12.json).

Keep four starts218–221 and three unchanged continuation seeds195/196/197.
Run36 full-task trials: original32+64hold, frozen rim grasp and frozen handle
grasp. Each replays96 prefix+96 recorded commands, admits the192 endpoint, then
continues normal Cosmos feedback through the unchanged600-action limit. All
scripted actions count. Compare both targeted recipes against the12 archived
ordinary-original trials and the12 new equal-time hold controls. No new grasp
point/gain/timing search, forecasting comparison, visual judge, weights or training.

## Verification already executed locally

- 128 CPU unit tests pass, including new total-budget, stale-conditioning,
  unknown-outcome and ordinary-versus-timing-control checks.
- 13 candidate-contract diagnostics pass.
- `check_worker_cpu.py` exercises the actual new simulator worker and independent
  auditor through600 synthetic trace commands,26 continuation receipts, three
  correctly timed image/state admissions and the final8-command remainder.
  It uses a CPU fixture with no simulator engine, GPU or model execution. It
  catches file-routing, admission-time and continuation-handshake defects; it
  does not qualify physics, endpoint transport or policy competence.
- Changed Python sources parse and the bounded isolated runtime route separates
  private reference/recorded-action binds from legal model inputs.

## Resume after connectivity returns

Do not ask for new experiment permission: the user's authorization persists.
First read the root handoff and inspect remote jobs/paths before creating any job.
Remote was last verified at frozen grasp sourcef84a8c9 during the previous closed
allocation; local completion-report commitd94887f has not been deployed there.
All current status checks failed before connecting, so current remote HEAD/GPU
idleness is unknown. Never infer idleness from a failed connection.

1. Verify remote HEAD/clean tree, all prior jobs terminal, source data and fresh
   GPU1/2 idleness. Deploy the prepared local source by a local Git bundle and
   fast-forward only; preserve all old source objects and outputs.
2. Run `python3 -B scripts/run_grasp_completion.py --freeze` once on DGX. It seals
   source/input/recorded commands,12 original outcomes,14 prior result hashes and
   30 preserved setup-failure hashes. Existing output paths must not be replaced.
3. Launch one owned bounded `grasp-completion01-coordinator` using
   `scripts/run_job.py`, timeout18000, command
   `python3 -B scripts/run_grasp_completion.py --run`.
4. Follow `outputs/grasp_completion_2026-11-12/full-01/events.jsonl`; perbranch
   finished receipts are independently audited. No failed-slot retry/replacement.
5. After terminal completion, recompute all new/native baseline evidence, preserve
   hashes/jobs/resource snapshots, export privately and inspect actual endpoints.
   Report all perorigin/plan/stream outcomes and both reference contrasts; retain
   unknowns and limits. Synchronize entrypoints and close allocation.

No outcome, native-utility improvement or prediction-quality effect is available
from this prepared experiment yet. Previous short-grasp successes stay unchanged.
