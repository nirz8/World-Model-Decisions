# Review suitability audit, 8 November 2026

The user cannot locate the microwave stop control or assess eventual success from the similar early future pictures. The review was poorly specified. The current human rating exercise is retired; no individual ratings or abstentions have been inferred from this general feedback. The original packs and raw runs are retained. No model, simulator, GPU, training or physical-actuation job was launched for this audit.

## Executed measurements

All four frozen blocks completed on 5 November. The DGX continuation finished at20:04:13 UTC and the local export follower at20:04:45 UTC. The latter checked all78 frozen action prefixes and generated four baseline analyses and96 review cards. Terminal coordinator records were read again on8 November; this is not a fresh GPU-health assessment.

| Quantity | Recorded result |
| --- | --- |
| Originating states / candidates | 8 / 24 |
| Principal episodes | 72 admitted, complete, successful |
| Technical duplicates | 6 admitted, complete, successful |
| Invalid or unknown episodes | 0 |
| Origins with observed binary-success candidate headroom | 0 of8 |
| Reviewed actual snapshot | action32, 1.6 seconds at20Hz |
| Microwave on at that boundary | 78 of78, explicit microwave latch only |
| First-success completion time | actions263–383, 13.15–19.15 simulated seconds |
| Prepared review cards | 24 predicted,72 actual |

First-candidate, native-value, uniform and leave-one-continuation-seed-out selection all have observed success1.0. This is a positive baseline, with no observed binary-success selection headroom. An all-zero observed gap or degenerate bootstrap interval on these data does not establish practical/population equivalence. Utility remains binary success by500 actions; completion times are context for the review mismatch, not a newly selected utility.

The72 principal actual images are three replays of each of24 frozen first32 prefixes. The continuation seed changes policy queries only after that screenshot, so these cards repeat an early motion by construction. Across each candidate's three principal replays, actual RGB changes by at most one level. The eight origins are not byte-identical observations (eight unique initial RGB byte sets, with different initial proprioception); visual similarity is not proof of identical inputs.

## Source inspection and visual evidence

Pinned RoboCasa fork: `edd9a328b3ec98050f42d194c1419307a79c4d87`, verified clean. The task file `robocasa/environments/kitchen/single_stage/kitchen_microwave.py` and fixture file `robocasa/models/fixtures/microwave.py` were read in full. File hashes and reading depth are in [the source ledger](evidence/source-ledger.json). Cosmos remains pinned at`18a2accadf4e7a3531e56754102af5a24d2316da`; its full implementation was not reread for this audit. The existing [forecast contract](../../docs/COSMOS_FORECAST_CONTRACT.md) still applies: decoded future timing is nominal and training targets can be end-clamped; only the recorded actual32 timestamp is directly verified here.

The task starts with the microwave's Python on/off latch true. Turn-off success requires that latch false and the gripper more than0.15m from the stop-button geometry. The fixture changes the latch through gripper contact with button collision geometry; opening the door also switches it off. The inspected state-change function does not update a visible power indicator. Therefore a still need not expose the relevant contact history or internal latch. This is a source-based observability concern, not a proof that every visual cue is absent, or that all successes used the intended button contact.

Visual inspection covers initial/predicted/actual32 views for development origin198, plus five existing legal observations from its candidate195/continuation195 rollout at actions0,32,128,256,372. The early wrist view faces the stove rather than the microwave keypad. A later wrist view shows STOP/CANCEL; its90-degree display rotation and2x enlargement make the lettering easier to read. No detail was synthesized, and this later view is task orientation, not a predictor/scorer input. The full bank has not been manually graded.

Local illustrations (ignored generated artifacts): [control reference](../../outputs/review_suitability_2026-11-08/task-sequence/stop-button-reference.png), [recorded sequence](../../outputs/review_suitability_2026-11-08/task-sequence/recorded-task-progression.png). Their source and output hashes are in the ledger. No new render or changed camera was used.

## Decision and limits

The early, weakly explained stills are unsuitable for the requested human assessment. This is a review-design finding. User feedback and short horizon alone do not prove information absence, a bad world model or an incorrect scoring function. In particular, native values are not established calibrated success probabilities. An automated judge could also make unsupported guesses; no backend is configured and no real automated scores have been produced.

The local index `outputs/comparison_review_2026-11-05/collection-01/index.html` now retires the task, with the original saved as`index-before-feedback-20261108.html`. Four original review packs and private mappings are unchanged. Their hashes were checked against the import records. Aggregate all-success outcomes were disclosed after retiring this rating request; a renewed human final-success evaluation on this bank would no longer be outcome-blinded.

M1 paired visual attribution remains unresolved. Before collecting more, jointly reconsider the decision distribution and legal evidence contract: supply a clear task/control reference, use an observable relevant interaction at a meaningful decision point, and match the temporal evidence available for predicted versus actual futures. Adding actual continuation videos only to one side would change the comparison. Larger crops can help orientation but cannot by themselves establish that an early still identifies eventual success. Preserve all-success states and simple baselines; no goal search, extra cases, speed utility, training or5090 allocation follows from this finding. Intended DGX software equivalence stays a working assumption; native parity and strict RGB qualification stay open.

## Reproduction and evidence

The local audit checks the completed mirror's result/run hashes, candidate/observation bundle integrity, episode admission/completion, outcome inventory and actual replay images. It writes exclusively to a fresh destination:

```bash
python3 -B diagnostics/review_suitability_2026-11-08/analyze.py \
  --output /tmp/comparison-review-audit-NEW.json
```

[Comparison audit](evidence/comparison-review-audit.json) records all candidate outcomes and file hashes. [Recorded task-state audit](evidence/recorded-task-state.json) records the read-only DGX check of all four coordinator results, the finite continuation result, and all78 boundary latches. Its input is each branch's existing `artifacts/<sim_job>/boundary32/initial-private-state.json` under the corresponding DGX`outputs/comparison_bank_2026-11-05/b{0,1,2,3}-01` run. Only the single`fixture_latches` key whose name starts with`microwave` is counted; the coffee-machine latch must not enter this check. Raw private state remains on RAID and never becomes scorer input. Legal exports and full command/state audits remain in the existing ignored local mirror and original DGX run directories.
