# Completed independent comparison cases

**Twenty-four new trials across four fresh starting situations supply no new
measured choice advantage.** In every situation, both proposal settings have
the same success rate over all three continuations. Better scoring of these
particular alternatives therefore cannot improve their measured task utility.
This does not establish that better future predictions cannot help generally.
The accurate-future scoring comparison was intentionally left unrun under the
rule frozen before collection; its effect is **unmeasured**, not a measured zero.

[Frozen design](../../docs/INDEPENDENT_CASES_2026-11-11.md),
[protocol](../../configs/independent-cases-2026-11-11.json),
[full analysis](evidence/final-report.json),
[independent audit](evidence/terminal-audit.json),
[allocation/source hashes](evidence/allocation.json).

![New comparison results](evidence/comparison.png)

## What ran and what happened

New reset seeds218–221, CoffeeSetupMug scene1/1, unchanged native sampler,
checkpoint and BF16 Torch reference. A96-command prefix uses six5-step queries,
executing16 commands each. From each identical current observation, freeze one
5-step and one20-step joint proposal using the same seed195. Each commits its
complete32-command action chunk, then receives unchanged5-step/16-command
feedback with continuation streams195/196/197. The utility remains first native
success by600 commands. All cases are retained; none was replaced or retried.

| New starting situation | Standard5 plan | Twenty-step plan | Useful success-rate difference |
|---|---:|---:|---|
|218|0/3|0/3|None observed|
|219|3/3|3/3|None observed|
|220|0/3|0/3|None observed|
|221|0/3|0/3|None observed|

All24 slots are valid and complete:6 successes,18 failures,0 unknown. Successful
trials finish at276–279 commands; all failures reach600. There are **four new
originating situations**, not24 independent situations. The three continuation
streams are repeated measurements of the same fixed first action plan.

Choosing one plan per situation gives12 saved continuation outcomes. Always5,
always20, uniform choice, the original joint-value selector, and the same-bank
best choice all obtain3/12 success. Independent enumeration of all16 possible
plan selections also gives3/12 in every case. This is finite-bank arithmetic,
not population equivalence or proof that the underlying success probabilities
are identical. The earlier210–213 bank stays separate development evidence;
only its210 case had different5/20 observed success means.

The current5/20 contrast changes joint sampling refinement, not a high-level
grasp strategy. Fresh starts alone did not turn it into a sufficiently useful
candidate set for this question.

## Accurate-future comparison: prepared, intentionally unrun

The primary planned contrast keeps candidate actions and the value scorer
fixed, comparing a same-codec reencoded generated prediction against the
actual legal128 endpoint. A native generated-latent condition diagnoses codec
effects. The actual endpoint is analyst hindsight RGB/robot proprio, not an
online learned improvement, complete physical state or guaranteed optimal score.

Before new collection, one exact regeneration on saved210 passed repeated VAE
encoding, unchanged encoded past, exact constructed action/current prefix and
zero proprio injection/readback error. An independent CPU BF16 calculation
matches all12,544 current-proprio latent elements bit for bit, without another
inference. These establish construction checks, not semantic scorer validity.

CPU preprocessing produced all eight eligible action-matched128 targets using
the official image transforms. No nominal endpoint was missing. Native outcomes
were separated into a private analysis key. The predetermined no-opportunity
gate then skipped the104 possible evidence-stage generation calls: no new
conditional futures, value answers or prediction-versus-actual utility estimate
were obtained. Error fields for those unrun conditions remain null. No generic
visual judge was used.

## Physical and visual diagnostics

These are post-outcome descriptions, not new success definitions or filters.
At128, both plans in219 have both-finger contact and lift the mug about46mm;
both plans in218/220/221 lack that contact proxy and have essentially unchanged
mug height. In218, two later continuations acquire contact and substantial lift
at482/504 but still fail the full task. A contact/lift proxy therefore cannot
replace full-task utility. In the older210 comparison, both candidates also
share coarse grasp/lift status despite different final success rates.

Representative three-camera current/predicted/actual/final sheets were inspected
for all four starts and both plans. No obvious missing/black, reversed-color or
frozen-view defect appeared. Those engineering sheets juxtapose upright raw
actual views with canonical predictions, so they are not pixel-aligned scoring
evidence or human semantic labels. Canonical targets remain saved for analysis.
Successful219 terminal tilt is9.0–11.2degrees relative to initialization; tilt
remains a separate quality diagnostic, without altered native labels.

## Audit, cost and preserved limitations

Execution source`edd212f7453fc5bb68d46d0b3fabe8cbe671b588`, collection`indep-01`,
coordinator`independent01-coordinator`. Completed at16:12:13 UTC on11 November,
18:12:13 Jerusalem; coordinator8045.89s (about2h14m), model-GPU jobs7814.00s.
There were632 collection calls plus one setup regeneration:633/857 allocated
generations. No inference failed, no automatic retry or extra state was used.

The independent source-array/state audit verifies:

- 12,467 executed branch commands plus384 unique prefix commands against arrays;
- 48 reconstructed reset/decision admissions, all with exact nonimage/proprio and
  physics difference0; four have RGB max1 with only2 changed channels, within
  the unchanged development allowance, so strict image equality is not claimed;
- 16 first-commit repeat comparisons, all exact in physics, nonimage and RGB;
- four distinct initial and four distinct decision arrays, none equal to old
  210–213 initial/decision arrays;
- 158,903,168 compressed reference bytes with file and decompression hashes;
- 124 frozen source hashes and ten previous result hashes unchanged;
- all43 owned jobs succeeded/terminal, fresh-idle launch provenance valid, both
  selected GPUs idle at closing audit.

112 CPU tests passed before execution; the completed114-test suite also passes.
The private export is454,183,429 bytes, SHA256
`c17744a1222eb9b514cf5d49b8fca66534ae2201177dc15192d8c3067e19d3bb`.
Raw arrays, compressed states and scene data remain ignored in the local
`outputs/independent_cases_2026-11-11/mirror` and private DGX run. Small evidence
here records the source, input hashes, setup, task results and terminal audit.

One descriptive provenance field in the legacy driver fell through to its old
engineering-scope string because the new flag was absent from that label's
conditional. The frozen protocol, argv, source, dedicated worker paths and task
records identify the intended independent comparison. Original records are
preserved; a subsequent local metadata-only correction fixes future labels.
No numerical/action code was changed or rerun to address that wording.

Four starts in one scene/task, three finite continuation streams, accepted
reference-software equivalence and the32-command prediction horizon limit
interpretation. No learned predictor improvement, scorer repair or general
negative finding about world models has been established.

## Next research decision

Change the candidate proposal mechanism before another batch with these same
sampling settings. A useful next prospective design should freeze a small set
of materially different grasp approach/timing actions and retain every start
and full-task outcome. Verify actual success-rate opportunity before spending
on future scoring, then apply the existing fixed-action, same-codec predicted
versus actual-evidence comparison. Coarse grasp/contact status can help diagnose
failures but cannot decide eligibility or replace eventual task outcomes.

The strongest objection is outcome-driven searching until a favorable ranking
case appears. Any follow-up must therefore freeze its alternative-action rule
and finite state budget before outcomes, report all tied cases, and keep any
development diagnosis separate from fresh confirmation. This is the next design
recommendation, not an allocated replacement campaign. This block is closed;
no additional collection, scoring or retry is allocated.
