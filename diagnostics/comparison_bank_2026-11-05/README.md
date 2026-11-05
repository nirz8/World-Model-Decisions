# DGX comparison bank — 5 November 2026

The subsequent "Run the plan" instruction allocates the remaining three declared blocks after terminal inspection. `finish_comparison_plan.py` waits for existing block0, audits exact panel/worker/artifact/start/action/time/outcome records, exports a small evidence subset, and runs blocks1–3 sequentially. It has a45000s outer bound, no retry/repair/substitution and unchanged per-block/worker limits. `watch_comparison_outputs.py` is a bounded read-only local follower: archive/hash/path checks, exact frozen-prefix verification, paired baseline analysis and review packs. The user will review pictures; automated-judge support is separate and its model/provider is not yet configured. Human/automated scores must remain separate.

Continuation startup is measured: DGX `comparison-finish-20261105-01` waits for the original block, local `comparison-export-20261105-01` follows exports, both≤45000s from clean helper commit7ddea38. Frozen model/simulator/control files still match00f2efd. The user selected human review plus automated support; [review instructions](../../docs/VISUAL_REVIEW.md) describe the shared legal-input contract, explicit abstention, separate judge analyses and pending backend. Synthetic adapter checks do not constitute actual visual-model inference.

Protocol and interpretation: [next milestone](../../docs/NEXT_COMPARISON_MILESTONE.md), [frozen configuration](../../configs/comparison-bank-2026-11-05.json). This directory contains the worker; generated arrays/episodes stay ignored on DGX RAID. The old pilot and strict-image/native-equivalence failures remain unchanged.

Live checkpoint5 November15:14 UTC: `comparison-b0-20261105-01` is running from code00f2efd, with10800s cap,24 planned episodes at198/199. First198/candidate195/continuation195 succeeds at372 actions; second is progressing. This is not a completed block or selection result. [Startup evidence](evidence/block0-startup.json) records clean source/protocol identity, exact first state/RGB, private state capture at32, separate model-exchange mounts and health during the owned run. [First episode check](evidence/first-episode-check.json) verifies full32 pairing/commands, every appended mobile command, indices,20Hz timing (maximum arithmetic error2.01e-12s) and first-success stopping. All three initial/predicted/actual views were inspected upright and distinct; no inference of general render reliability. [Tools QA](evidence/tools-qa.json) is synthetic only:12 review items, response identity, known-choice accounting and missing-state preservation pass; JavaScript syntax check passes.32 local CPU tests pass; DGX host passes30 with two expected NumPy skips. Actual review responses and later blocks remain pending.

Prepared: bounded block coordinator, initial-state admission with separately declared tiny RGB allowance, full state capture at32, crossed continuation seeds and separate technical duplicates, fixed selection controls, paired analysis, and an offline outcome-blinded visual review pack with a validated response importer. CPU tests verify unknowns, state/RGB separation, held-out-repeat choice, tie behavior and review identity. Preparation is not execution or a completed research milestone. Inspect CURRENT_STATE.md and actual job records for live status.

Run one block from the clean synchronized DGX checkout:

```bash
python3 -B scripts/run_job.py --job-id comparison-b0-20261105-01 --timeout-seconds 10800 --detach -- python3 -B scripts/run_comparison_bank.py --block 0 --run-id b0-01
```

Do not repeat an existing ID or automatically allocate all blocks. The coordinator itself also enforces an elapsed-time cap; each worker independently checks idle/excluded GPUs and has a smaller query/time limit. Simulator state and outcomes are outside model mounts. Both the model deployment and old strict qualification flags remain explicit.

After a block finishes, mirror only its small legal observation/candidate files and JSON result for local CPU analysis. Optional private boundary physics JSON is an analyst-only mirror. Build a visual review pack without giving the reviewer its private mapping:

```bash
python3 -B scripts/build_comparison_review.py --run outputs/comparison_bank_2026-11-05/b0-01 --output outputs/comparison-review-b0
python3 -B scripts/analyze_comparison_bank.py --runs outputs/comparison_bank_2026-11-05/b0-01 --output outputs/comparison-b0-analysis.json
python3 -B scripts/analyze_comparison_bank.py --runs outputs/comparison_bank_2026-11-05/b0-01 --review outputs/comparison-review-b0/private-key.json /path/to/future-judgments.json --output outputs/comparison-b0-reviewed.json
```

The review HTML contains instruction/current/future pictures, shuffled identifiers and the same rubric only. It excludes native values, candidate identities, continuation/outcome records and private state. Actual native images are flipped upright once; predicted images retain their decoded upright convention. No camera settings, task images, horizons or score thresholds are altered based on outcomes. A judge can still recognize synthetic appearance; interpret any predicted/actual gap accordingly. Abstention is missing judgment, not task failure. Review completion and score coverage are separate fields.
