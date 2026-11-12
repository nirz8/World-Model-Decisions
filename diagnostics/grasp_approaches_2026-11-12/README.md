# Completed grasp approach and timing comparison

**More accurate future evidence did not change the selected plan in this test.**
Actual endpoint evidence reduced decoded image error by 78% and the declared
hand-position readout error from 59.3 mm to 3.7 mm against reencoded predictions.
The fixed scorer nevertheless chose the original plan at all four starts.
Every candidate also had the same measured task-success rate within each start,
so this bank cannot demonstrate a task-success benefit from better selection.
This is a completed development diagnostic, not a general negative result about
world models or a validated predictor/scorer repair.

[Frozen design](../../docs/GRASP_APPROACHES_2026-11-12.md),
[protocol](../../configs/grasp-approaches-2026-11-12.json),
[full analysis](evidence/final-report.json),
[independent audit](evidence/terminal-audit.json),
[source allocation](evidence/allocation.json),
[run and sealed preparation hashes](evidence/run-contract.json).

![Outcome and future-evidence comparison](evidence/comparison.png)

## Actions and full-task outcomes

Reuse the four existing CoffeeSetupMug development starts 218–221 in scene 1/1,
their exact 96-command prefixes, checkpoint and BF16 Torch reference. The plans
commit 32 commands, then use unchanged five-step/16-command feedback with three
continuation streams 195/196/197. Utility remains first native success by 600
commands. All starts, plans and outcomes are retained without replacement.

| Start | Original, cached | Delayed close | Side minus + delay | Side plus + delay |
|---|---:|---:|---:|---:|
|218|0/3|0/3|0/3|0/3|
|219|3/3|3/3|3/3|3/3|
|220|0/3|0/3|0/3|0/3|
|221|0/3|0/3|0/3|0/3|

All 36 new trials are valid: 9 successes, 27 failures, 0 unknown. Reusing 12 original
outcomes gives 48 total full-task outcomes: 12 successes and 36 failures. These
are four starting situations with repeated continuations, not 48 independent
situations. Successful new trials finish at 278–282 commands; cached successes
finish at 276–279. Every failure reaches 600. Four additional baseline endpoint
controls stop at 128 and are not counted as task-success trials.

Always-original, each fixed intervention, uniform selection, each of the three
future-evidence selectors, and the best choice available in this bank all give
3/12 chosen continuation successes, or 25%. Independent enumeration of all 256
possible four-plan/four-start selectors gives that same result. Selection regret
and both paired evidence contrasts are 0. The descriptive four-origin bootstrap
interval is [0,0] because every observed difference is 0; it is not evidence of
population equivalence or identical underlying success probabilities.

## Accurate evidence, unchanged choices

All 16 candidate actions and 48 sampled futures/native scores were sealed before
any new simulator outcome. Four exact original-proposal regenerations precede
collection. The fixed V20 scorer then compares native predicted latent,
decoded/reencoded prediction, and actual legal 128 RGB/robot proprio passed
through the same codec. All 16 nominal endpoints are available. Three fixed
readouts are averaged; each selected plan uses all three continuation outcomes.
No value-seed/continuation-seed pairing is used. Native success, contacts, object
state and final outcomes are excluded from the scorer inputs.

The primary contrast holds actions and scoring fixed and changes reencoded
prediction to actual evidence. Native to reencoded prediction diagnoses codec
effects. The actual endpoint is hindsight observable evidence at 128, not full
physical state, a 600-command forecast, a learned predictor upgrade or a guaranteed
optimal value. Repeated actual-evidence inputs are identical across value seeds.

| Mean error against canonical actual 128 | Native prediction | Reencoded prediction | Encoded actual endpoint |
|---|---:|---:|---:|
|RGB MAE, divided by 255|0.04894|0.05304|0.01145|
|RGB MSE, divided by 255²|0.01351|0.01373|0.000357|
|Normalized 9D robot-state MAE|0.05704|0.05709|0.000597|
|Hand-position readout error|59.71 mm|59.35 mm|3.70 mm|

Actual evidence improves all four error measures for each of the 16 candidates
after averaging its three readouts. Hand position comes from the declared
averaged 9D latent readout and inverse normalization, not an external visual
judge. Residual error includes codec reconstruction and proprio quantization.
These fidelity measures do not independently establish correct contact semantics.

All 12 mean-score selections and all 36 single-readout selections retain the
original plan. Reencoded-to-actual mean candidate-score change is −0.00159;
the largest absolute change is 0.01000. Original-plan margins are 0.00599–0.01028
with reencoded predictions and 0.00528–0.01087 with actual evidence. Thus the
scorer responds numerically to evidence, but the measured fidelity improvement
does not change choices. Equal candidate utilities prevent judging that
unchanged choice as a task-success ranking error.

## How different were the approaches?

Closing is delayed four commands, or 0.20 s. The lateral edits add/subtract 0.08
to translation coordinate 1 during the first eight commands, conditional on that
same closing delay. The actual maximum hand-path separation from delayed-close
alone over commands 97–128 is only 2.43–7.91 mm across the eight lateral contrasts.
These were local trajectory adjustments. They did not create a different
measured grasp outcome at 128: all four 219 plans show the both-finger contact
proxy and 42.7–46.0 mm lift; the other starts lack that contact proxy and show
essentially unchanged mug height.

Later behavior can differ despite identical binary utility. Some 218
continuations acquire contact/lift later and still fail the full task. Native
positive 219 final tilt ranges 6.5–18.1 degrees relative to initialization.
Contact, lift, tilt and completion speed remain separate diagnostics; no task
label is changed. Twenty-eight private engineering sheets were generated.
Inspection covered all 48 final states in three cameras, all 16 representative
wrist evidence comparisons, and two additional side-camera evidence sheets.
No obvious missing/black, camera-order or color-channel defect appeared in
those inspected sheets. This is engineering inspection, not new human labels.

## Secondary value diagnostic and limitations

The source-configured value target discounts future reward; raw values are not
success probabilities. A secondary diagnostic was declared at 11:39:16 UTC,
after twelve new outcomes but before any reencoded/actual scoring answers.
It compares mean values with mean `success × 0.99**max(actions−128−1,0)` over the
three continuations; failures within 600 contribute 0. The declaration, source
hashes and unfavorable results are preserved in the
[analysis notes](analysis-notes.md) and [declaration](evidence/secondary-analysis-freeze.json).

Value MAE is 0.20377 native, 0.20401 reencoded and 0.20140 actual; MSE is 0.05366,
0.05386 and 0.05274 respectively. The original plan is also slightly faster on
average at 219 and has the largest analytic discounted return there. Every
evidence selector obtains the same chosen return 0.05593 over four starts.
The small descriptive error reduction is not a new success gain or a calibration
qualification. Complete checkpoint training-mixture/horizon coverage remains
unverified; source configuration is not a record of the actual training run.

The original plan retains its raw generated action latent, while edits use the
official repeated-action injection. Physical commands match the intended edit
within 2.39e−7, but this does not equalize action representations across plans.
Actual versus reencoded evidence fixes that representation within each plan;
the overall original-plan preference could still concern action format,
off-policy coverage or other scorer/interface limitations. A retiled-original
inference control was not allocated. No attribution to pure timing causation,
native planning competence or absent future information follows.

The strongest design limitation is still a candidate set with no observed
within-start success difference. Four previously inspected development starts,
one scene/task, finite continuations and short 128 evidence further restrict
interpretation. The accurate-future comparison now ran directly, but it does
not establish whether an attainable predictor upgrade improves useful choices.

## Audit and closure

Execution source `27b71d590fdbcab25fd6417b6c59f2f7931fdc17`, run `grasp-01`,
coordinator `grasp01-coordinator`. Completed 14:18:03 UTC on 12 November 2026,
16:18:03 Jerusalem. Coordinator 14,785.95 s, about 4h6m; model-GPU jobs 14,433.10 s.
All 1,096/1,276 allocated generations are accounted for: 100 preparation,
900 continuation and 96 post-evidence calls. No inference failed or retried.

The independent audit verifies:

- 19,234 new/control source-array commands, 6,234 cached baseline commands and
  384 unique prefix commands; 20 Hz timing and native outcome traces agree;
- 84 reconstructed state/observation admissions, all physics difference 0 and
  exact nonimage/proprio; seven have only 2–6 one-level image-channel differences
  within the unchanged development allowance, so strict image equality is not claimed;
- 24 repeated modified-plan endpoints exact in physics, nonimage and RGB;
- four exact proposal regenerations, 16 official action roundtrips, 196 generation
  traces, 192 conditional current/action checks and 144 value-future preservation checks;
- exact encoded past and same-codec action/current construction; actual tensors
  identical across their three value seeds; canonical targets/hash/outcome separation;
- 205,781,515 compressed reference bytes with file/decompression hashes;
  130 frozen source hashes and eleven previous result hashes unchanged;
- all 63 owned jobs succeeded/terminal, bounded fresh-idle locked launch provenance
  valid, and selected GPUs 1/2 idle at the closing audit;
- 117 CPU unit tests and 13 candidate-contract diagnostics pass; all ten experiment
  and analysis Python files parse.

Private export 835,019,349 bytes, SHA256
`3e45784168cc94c09739580cd9acccdf841a5dbfbcf5c1278f892d9cef324302`.
The manifest was verified before safe extraction of 9,685 regular files. Raw
states, arrays, weights and inspection images remain private/ignored under
`outputs/grasp_approaches_2026-11-12/mirror` and the DGX run. Small provenance,
analysis and check summaries are versioned here. No training, new weights,
generic visual judges, physical actuation, replacement starts or publication ran.

## Next research decision

Calibrate a substantially different grasp/recovery movement in short endpoint
replays before another full-task batch: open, retreat, realign and reapproach
offers a concrete prospective alternative to these millimetre-scale offsets.
Measure its physical path first and equalize original/modified action formats.
Use a finite prespecified development set, retaining failures and ties; then
require an independent confirmation set for any method claim. Existing saved
choice-informative cases can provide a positive control for the scorer rather
than assuming it will exploit accurate evidence.

This is a recommendation for the next design, not a new execution allocation.
The present allocation is closed: no further collection, scoring or automatic
retry is allocated.
