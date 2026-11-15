# Completed saved-plan action representation screen

**The proposed correction produces a small change, below the predeclared practical threshold. New task trials remain paused.**

Removing differences among the 56 internal action copies reduces the error in
predicting the difference between two plans from 1.310 to 1.198 mm (8.59%, or 0.1125 mm).
Three of four origins improve; 210 gets worse. The frozen screen required at
least 20% improvement, so this intervention is not promoted. This is a small
attainable fidelity change in a development bank, not a validated research method
or a general claim that action representation never matters.

[Protocol](../../docs/ACTION_ENCODING_SCREEN_2026-11-15.md),
[frozen configuration](../../configs/action-encoding-2026-11-15.json),
[results](evidence/final-report.json), [independent audit](evidence/terminal-audit.json).

![Same-command comparison](evidence/comparison.png)

## Measured changes

|Measure|Original code|From decoded commands|Rearranged copies|
|---|---:|---:|---:|
|Hand endpoint-difference error,mm|1.310|1.198|1.243|
|Absolute hand endpoint error,mm|40.958|40.909|40.955|
|RGB MAE,% full scale|4.95213|4.95268|4.95228|
|Chosen saved continuation successes|6/12|6/12|6/12|

The main metric concerns the **difference between candidate endpoints**, not
absolute pose accuracy or object contact. Absolute pose improves only 0.049 mm
(0.12%); image error is essentially unchanged and slightly worse. The same-seed
hand-position change after command-only reconstruction averages 0.518 mm. Ordinary
within-plan differences across the three forecast seeds average 7.705 mm for the
raw representation. Those descriptive absolute sampling distances are not
confidence intervals for the paired effect-error comparison.

|Origin|Original effect error,mm|Command-only,mm|Rearranged,mm|
|---|---:|---:|---:|
|210|0.769|1.157|1.084|
|211|2.209|1.944|2.220|
|212|1.456|0.916|1.076|
|213|0.807|0.775|0.593|

The actual endpoint separation between the two physical plans is only 0.272–2.860 mm.
Predicting no difference gives mean effect error 1.248 mm; command-only is only
slightly better than that simple reference. Robot proprioception does not certify
correct mug contact, holding, support or tilt predictions.

## Choices and limits

|Origin|Original-code future|Command-only future|Rearranged future|Saved success comparison|
|---|---:|---:|---:|---|
|210|20|20|20|plan5:1/3;plan20:3/3|
|211|5|5|5|both0/3|
|212|20|5|5|both3/3|
|213|20|20|20|both0/3|

One choice changes at 212, where both plans have identical measured native utility.
Only 210 distinguishes candidate utility and all methods choose its better plan.
Every method therefore retains 6/12 cached successes, matching always20 and the
bank ceiling. This bank has no measured gain available over the existing averaged
selector. No new closed-loop trial or generalized choice benefit was tested.
All three stored continuation outcomes are used for each selected plan; forecast
seeds are never paired to a lucky continuation outcome. Native success by 600
commands and the earlier tilted-positive labels remain unchanged.

## Controlled intervention and audit

The eight archived 5/20-step proposals at 96 retain their exact physical 32-command
arrays and matched actual 128 endpoints. Legal current images/proprioception and
cached generated latents are model inputs; actual targets and utility labels are
analyst-only files outside the container mounts. All forms are admitted with the
installed native CUDA action decoder. Command-only reconstruction removes almost
all copy residuals, with<=1.3352e-5 numerical correction per latent entry to
preserve exact decoded commands. The permutation control reverses only coordinates
whose native means remain bit-identical, leaving others in the original ordering:
125–152 of 224 coordinates change. Each coordinate's original 56-value multiset is
preserved exactly. This is a partial coordinate-wise permutation, not full reversal.

All conditions use F20 and common 305/306/307 seeds. All V20 readouts use the same
command-only action frame and 405/406/407 seeds, isolating future evidence from
direct scoring-format preference. The independent CPU audit checks 146 saved input/
output tensors,72 fixed future prefixes and common-format value inputs, 8 cached
context replays, 2 exact duplicate futures and 24 unchanged raw conditional futures
against their archived tensors. All 24 raw forecasts match exactly, including the
cross-device reference-profile replays.72 scalar values are independently
recomputed. 57 frozen source files,33 input files and 18 earlier result hashes pass.

A secondary comparison reuses 24 archived raw-action V20 readouts against new
common-action readouts on the exact same raw futures: all other context/future
arrays match. Mean absolute score change is 0.0000858. This is descriptive reuse,
not another model test or a claim that every earlier format confound is resolved.

## Execution and preserved setup failures

The scientific matrix is complete: 72 new futures+72 scores+2 deliberate repeats
=146 denoising calls; zero new proposals, simulator/task trials, judges, weights or
training. All four actual inference workers succeed. TotalGPU-job time including
preserved startup/admission failures is 3268.83/5100s. Both used GPUs 2/3 are
idle at closing; all 12 owned remote jobs are terminal. 148 workspace unit tests, including four new action-encoding tests, pass.

Preserve the host NumPy-import failure before any job, the first CUDA full-reversal
admission failure, and two missing asset-lock startup failures before model loading.
Their corrections precede any denoising answer and preserve all source freezes.
The packaging correction is an exception to the earlier setup-stop wording,
recorded explicitly; no answered scientific case is rerun and no model/profile
sweep or threshold change is made.
At the second wave the host GPU-idle guard declined 212 before creating a job or
request. A later fresh idle check permits only that original unlaunched slot under
unchanged source04; no answered model case is retried or replaced. Its bounded
supervisor succeeds. The initial coordinator retains its stopped state rather
than being rewritten as a success. [Setup amendments](../../docs/ACTION_ENCODING_SCREEN_2026-11-15.md#pre-inference-setup-records-and-amendment)
and [terminal records](evidence/terminal-audit.json) retain these details.

Private raw/source snapshots and logs:
`/raid/users_data/nsassy/World-Model-Decisions/outputs/action_encoding_2026-11-15`.
Local full analysis/mirror: `outputs/action_encoding_2026-11-15`.
Execution uses source04 with [exact source/input hashes](evidence/freeze04.json),
not an unrecorded upstream edit. No publication or push is performed.

**Decision:** close this bounded screen. Do not treat the small observed
sensitivity as a proven causal defect or promote this correction as the main
research direction. Further research design can discuss the result; no new task
trials, release comparison, model sweep, retry or training follows automatically.
