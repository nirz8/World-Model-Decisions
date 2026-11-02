# Current PandaVLA Research State

Status: authoritative handoff as of 2026-10-11.

Use this page for current operating policy and research authorization.
Experiment reports preserve detailed evidence, but their older defaults and
“next step” language do not override this page.

## Current snapshot

- **Cross-query-label pilot closed; final analysis complete (2026-10-11):** on
  `research/motion-only-cross-query-encoding`. The intervention changes only
  eligible, in-range h3 motion labels in a matched Ready continuation and adds
  an independently source-timed outcome monitor. It does not change global
  runtime defaults, collect demonstrations, or reopen completed h3/event work.
  The 2026-10-06 authorization permits 11 query-issued monitor qualification
  attempts total: three preserved earlier attempts plus eight repaired
  development conditions. Monitor v2 uses Isaac's simulation clock, not the
  object's legacy ROS/wall stamp, checks the latest window, and journals
  measurements independently of policy RPCs. Earlier timing results are not
  simulator-duration qualification. Focused tests and synthetic ROS transport
  passed. All eight repaired live conditions passed measurement qualification
  (11 total query-issued attempts including preserved earlier failures), with
  zero decoding/sampler errors, correct e3/e4 dispatch, complete passive tails,
  and maximum simulator-source gap 50 ms. Native-loader parity passed for all
  28,118 queries; all 25,705 changed motion targets also passed full float32
  position/yaw composition. Both ten-update Docker training smokes passed with
  identical initial trainable weights and presentation order. The sequential
  L-then-M 40K training stage completed both arms: 160,000 presentations each,
  all 5K/10K/20K/40K checkpoints, zero nonfinite updates, and final LR 2.5e-5.
  Smoke weights did not initialize either long run. The separately frozen
  256-slot evaluation launched on 2026-10-07: 24 Ready plus eight near-contact
  identities, four L/M × e3/e4 conditions and two counterbalanced passes.
  Both full-task 40K checkpoints are fixed; timed completion is primary and
  historical scorers are shadow-only. All 256 slots completed: Ready L/e3,
  L/e4, M/e3, M/e4 = 23/32/18/32 of 48; near-contact = 7/13/10/13 of 16.
  Five invalid setup attempts were retried; zero identities exhausted and no
  results flagged integrity review. Stack/sidecar cleanup was verified.
  E4 had higher observed completion for both arms; modified labels did not
  improve aggregate e4 counts. Equal totals hide paired wins and losses.
  Frozen paired scene-stratified analysis is complete: primary Ready M/e4 minus
  L/e4 = 0 points, 95% interval [-14.58, 14.58], ten gains/ten losses. All 256
  measurement streams are healthy; every credited success is active, none
  tail-only. Offline prediction diagnostics were not performed; no new inference
  will fill them for this paper. The earlier Ready checkpoint rerun is deferred,
  out of scope. See [final analysis and closure](/home/nir-sassy/SAIL/PandaSim/docs/v5_motion_only_study_closure.md),
  [initial descriptive results](/home/nir-sassy/SAIL/PandaSim/docs/v5_motion_only_cross_query_results.md)
  and [qualification and commands](/home/nir-sassy/SAIL/PandaSim/docs/v5_motion_only_monitor_qualification.md).
  Equal inference noise does not require equal query-zero predictions across
  independent restores. No runtime promotion or statistically established
  regression from the earlier 10/12 Ready panel is claimed.
- **Bounded offline audit complete (2026-09-22):**
  [Geometry](/home/nir-sassy/SAIL/PandaSim/docs/paper/cross_query_geometry_audit.md) covers all 800 episodes and 37,546
  nonterminal query links; median full-task/Ready discrepancy 0.617/0.843 mm,
  p95 4.128/8.906 mm. Tails concentrate in motion; all 1,600 event boundaries <2 mm.
  [Timing inventory](/home/nir-sassy/SAIL/PandaSim/docs/paper/timestamped_scoring_feasibility.md) finds no complete
  source-timed outcome series in 332 archived rollouts. No labels, scores, runtime
  or historical outcomes changed by that audit. The separately authorized matched
  encoding study is now complete and closed as described above. Reports/code are authorized
  tracked exceptions; private tables/figures and the manuscript remain local.

- **Final coauthor paper package (local-only, 2026-10-11):**
  [article, scientific supplement and paired-analysis sources](/home/nir-sassy/SAIL/PandaSim/docs/paper/adaptation_execution_final/README.md)
  integrate the completed geometry census and motion-only study with historical
  adaptation, Ready and runtime evidence. Earlier paper packages remain unchanged.
  No new inference, scorer change, promotion or experimental follow-up is pending.
- **Earlier Ready-integrated paper revision (local-only, 2026-09-22):** see the
  [actual article/supplement](/home/nir-sassy/SAIL/PandaSim/docs/paper/adaptation_execution_ready/README.md) and
  [durable direction](/home/nir-sassy/SAIL/PandaSim/docs/paper/adaptation_execution_direction.md). Organized around
  fixed-interface Ready capability, acquisition with bounded retention, and
  prediction versus deployment. The 20K and clean40K studies remain separate;
  the latter uses one continuation seed and the previously opened panel.
  Original manuscripts/evidence stay unchanged. This writing assignment runs
  no experiments, changes no runtime defaults and makes no paper commit/push.
- **Paper direction broadened to adaptation and planner-mediated execution.**
  See [durable direction](/home/nir-sassy/SAIL/PandaSim/docs/paper/adaptation_execution_direction.md) and the
  [reader-facing manuscript sources](/home/nir-sassy/SAIL/PandaSim/docs/paper/adaptation_execution/README.md).
  Scope, optimizer and initialization comparisons are recovered from historical
  records, not inferred from today's defaults. Development selection is not
  final evaluation. This authorizes evidence integration only; any proposed
  experiment requires separate explicit approval. Runtime/h3/repeatability
  remains closed, and earlier manuscripts/evidence remain unchanged.
- **Runtime/h3 diagnostic program closed**, with user acceptance of `66a6a7b`
  as completion of the bounded repeatability control. The follow-on assignment
  is paper preparation from existing evidence only; see the
  [paper evidence handoff](/home/nir-sassy/SAIL/PandaSim/docs/v5_runtime_paper_evidence_handoff.md). Historical
  panels, the fresh 192-run panel and selected repeats remain separate. Private
  artifacts stay local. No simulation, inference, training, collection,
  ablation, runtime promotion or automatic follow-up is authorized by this
  closure. The research Git branch is retained for provenance, not deleted
  or merged as part of the paper assignment.
- **Native-e4 repeatability control complete: 12/12 valid, zero invalid
  attempts.** Six selected checkpoint/cell identities were run in two separated
  passes. Strict outcomes were 3/6 then 6/6; zero-margin 4/6 then 6/6. Three
  strict-outcome flips include one inset-only flip and two physical-task flips.
  All six pairs had different query-0 inputs/predictions, and measured TCP
  separation ≥2 mm appeared after q0 in five pairs and q2 in one, before
  opening. Exact noise matched; observations did not. The ordered-pass pattern
  does not identify physics/render/capture or session effects. No promotion,
  training or follow-up ran; all runtime services stopped. Original 192-panel
  regeneration now explicitly reports seven invalid attempts versus zero
  setup-exhausted identities, preserving prior artifacts and scores. See the
  [repeatability report](/home/nir-sassy/SAIL/PandaSim/docs/v5_native_e4_repeatability.md).
- **Runtime evidence complete: 192/192 valid trials.** On 32 fresh near-contact
  cells, strict e3/e4/e4-with-h3-open-suppressed results are **24/31/27 of 32**
  for full-task warm-start seed 20260818 and **27/27/29 of 32** for seed
  20260819. E4−e3 is +21.88 points [6.25, 37.50] for the first model but
  0 points [−15.63, 18.75] for the second. Native h3 opening has no demonstrated
  consistent completion advantage; suppression is not promoted. E4 uses
  fewer queries on both models, but only the first has a supported measured
  query-cycle time improvement. Both checkpoints, all input/noise/history
  evidence and the original 81 scored records passed final validation.
  Seven invalid setup attempts are preserved separately; new measured-scene
  checks caught four bad resets before inference. Qualification passed 12/12,
  the affected repair suite passed 289 tests, and all runtime services stopped.
  The authorized 4 mm old-anchor/3 mm new-anchor spacing and historical 5 mm
  capacity certificate remain explicit. No default or follow-on experiment
  is authorized by completion. See the [full report](/home/nir-sassy/SAIL/PandaSim/docs/v5_paper_runtime_evidence.md).
- **Ready-to-pick-and-place extension demonstrated on the fixed repeated panel
  (2026-09-18).** The original frozen allocation did
  exhaust at 164/200; that
  historical attempt ledger remains immutable. With explicit user approval, a
  small matched control established that continuous teacher phase execution
  followed by genuine-boundary coherent-e3 conversion could fill the missing
  capacity. The resumed design retained all 164 original active episodes, added
  ten valid prior siblings and 26 conversion-valid continuous-plan episodes,
  reaching exactly **200 episodes at 160 train / 16 validation / 24 test**. This
  is the full predeclared corpus, not a reduced-corpus workaround.
  Native LeRobot materialization and exact query/image/action binding passed for
  **28,118 train / 4,821 validation / 1,853 test queries**; parent processors are
  unchanged. The learning-integrity checks passed and the single seed-20260916
  continuation completed 20K updates / 80K presentations from the immutable
  full-task parent. It scored Ready 8/12 and near-contact 7/8, missing the fixed
  Ready threshold by one. The subsequently approved clean 40K experiment
  restarted from that same immutable parent with fresh optimizer/scheduler
  state, the original full-task 40K schedule, and the unchanged frozen corpus.
  It completed 40K updates / 160K presentations and all 5K/10K/20K/40K
  checkpoints. Development was parent Ready 0/6, near-contact 4/4 versus 40K
  Ready 3/6, near-contact 4/4. On the fixed confirmation panel, parent scored
  Ready **0/12**, near-contact **7/8**, while 40K scored Ready **10/12**,
  near-contact **7/8**. This gives ten positive Ready flips, no Ready losses,
  one near-contact gain and one near-contact loss. Every declared gate passed;
  the machine decision is `ready_extension_demonstrated`.

  This follow-up deliberately reused the already opened identities so it is a
  direct repeated-panel comparison, not a new sealed confirmation. The parent
  near-contact count also changed from 8/8 in the earlier run to 7/8 here,
  underscoring run-to-run variation. One invalid pre-query setup was retried,
  no identity exhausted, all 60 physical development/confirmation slots
  completed, and all services stopped. Automatic runtime/hardware promotion is
  false and no follow-on launched. See the
  [bounded program report](/home/nir-sassy/SAIL/PandaSim/docs/v5_ready_full_task_extension_plan.md).
- **Ready diagnostic completed:** the current full-task seed-20260818 40K
  coherent-e4 policy did not approach/grasp from four canonical-Ready scenes.
  Teacher completed 4/4. Three policy runs exhausted 62 queries without closing;
  a fourth was interrupted by a MoveIt heap crash at query 40 after substantial
  divergence. Initial lateral errors 113–182 mm ended at 246–420 mm. This limits
  the near-contact claim; it does not invalidate it. See the
  [Ready diagnostic](/home/nir-sassy/SAIL/PandaSim/docs/v5_ready_pick_place_e4_diagnostic.md). No collection or
  training followed; all runtime services are stopped.
- **Lift-only reference:** the original B2/O3 40K pair, coherent e3. The
  capability map below is completed history, not the latest full-task panel.
- **Full pick-and-place:** the lift-policy-warm-start 40K pair is a different
  set of checkpoints. Seed 20260818 with coherent e4 completed **92/96** strict
  versus archived e3 **79/96** on the exact original 32 cells and three
  inference bases. Zero-extra-inset scores were 93/96 versus 81/96; medium
  improved 15/24 to 23/24, wide 23/24 to 24/24, and mean queries 42.70 to 27.94.
- The separate 24-new-cell matched panel favored e4 22/24 versus 19/24 but
  had an inconclusive success-rate interval. Do not pool the panels or count
  repeated noise bases as independent scenes.
- E4 is the stronger tested full-task candidate, **not a global default
  change or protected/hardware promotion**. Seed 20260819 has no equivalent
  96-identity e4 result; its current e3 reference remains 74/96.
- First open executed at h3 in 91/96 e4 cases. This supports an execution-
  horizon explanation for many old release failures without introducing a
  separate event head, new threshold, or pending-open rule.
- Four strict e4 misses remain: two early grasp losses, one MoveIt process
  crash after placement, and one 5 mm-inset-only miss. Contacts did not decrease.
  Soft continuation was enabled but not used in this e4 panel.

See [the 96-identity analysis](/home/nir-sassy/SAIL/PandaSim/docs/v5_coherent_e4_original96.md),
[independent confirmation](/home/nir-sassy/SAIL/PandaSim/docs/v5_coherent_e3_e4_confirmation.md), and
[documentation index](/home/nir-sassy/SAIL/PandaSim/docs/README.md). Historical data, checkpoints, and reports
remain immutable. No new collection/training/recovery or runtime-default
promotion follows automatically from this handoff.

## Lift-only capability reference (completed)

Phases 1 and 2 of the capability-expansion program are complete. Phase 1 separates fixed
execution horizon from execution composition, confirms the selected runtime on
new cells, and reranks every compatible existing checkpoint family.

On development cells, coherent e3 held 8/8 while cached row-by-row e3 held 6/8,
coherent e2 held 5/8, cached e2 held 3/8, and e1 held 4/8. On eight genuinely
new balanced cells per training seed, coherent e3 held 16/16 versus 15/16 for
coherent e2, with zero close-timing flags in either arm. Mean queries fell from
11.44 to 8.81. Every e3 band held 4/4 and both B2/O3 seeds held 8/8.

Phase 2 then tested both policies on four balanced sentinel scenes under three
new deterministic inference-seed bases. Coherent e3 held **23/24 (95.8%)**:
11/12 and 12/12 by training seed, with aligned/inner/medium/wide results of
6/6, 5/6, 6/6, and 6/6. Mean policy queries were 8.42. The only miss was an
executor-tolerance stop. A generic action-consistency selector held 22/24 and
used 11.13 queries, so it did not replace fixed e3. Both runtimes replayed the
four exact teacher paths at 4/4.

The lift-only capability program's research selection is:

```text
decision: promote_coherent_e3_as_monitor_only_research_runtime
candidate: B2/O3 40K seeds 20260818 and 20260819
execution: planner_waypoints rows 0-2, then re-observe
rollback: coherent e2
checkpoint-declared control: e1/re-observe
operational fallback: V6-F 015000
production/protected promotion: not authorized
protected recovery collection: not authorized
capability-map status: complete through canonical-Ready zero-shot
```

The Phase-2 decision is intentionally practical rather than a perfection
gate. Four query-boundary geometry flags occurred under fixed e3, but a later
execution-time audit showed that all four closes were gate-valid after their
preceding motion rows; there were no post-terminal queries. Corrected contact evidence found 48 profile-relative
unique unsafe contacts across all 24 fixed-e3 rollouts. Contacts remain
informational here, and hardware/protected qualification was not assessed.

The first Phase-3 difficulty axis and its independent confirmation are
complete. Eight exact-cell teacher twins
solved all eight 40-60 mm XY starts. Both locked B2/O3 40K policies then held
8/8 under fixed e3 (16/16 overall), across all eight directions and both 45/55
mm radii, at 11.125 mean queries. One actual execution-time close occurred
outside the strict gate and still held; 35 profile-relative unique unsafe
contacts occurred across all 16 learned rollouts. These remain monitor-only
diagnostics. The discovery authorized a small independent confirmation, not
production/hardware promotion or a full-task claim.

The independent confirmation used eight more table anchors, restoration
seeds, and matched inference seeds. Teacher twins again solved 8/8, and both
locked policies again held 8/8 (**16/16 overall**) across every direction and
both 45/55 mm radii. Mean queries were 11.5625. One close executed outside the
strict geometry gate at 20.04 mm XY error and still held. Every rollout had
one real open-to-closed transition, while three also sent a redundant
already-closed command. The profile recorded 36 unique unsafe contacts across
all 16 monitor-only runs; this remains descriptive. The next authorized axis
was increased starting height with XY/yaw/visuals held fixed.

That increased-height discovery and its independent confirmation are now
complete. The discovery reused four matched
aligned/inner/medium/wide sentinel scenes at 75 mm and 105 mm above contact.
Teacher twins were 8/8. Both B2/O3 policies were 8/8 (**16/16 overall**), both
heights were 8/8, and all four XY bands were 4/4. Mean queries increased from
8.625 on the matched 45 mm reference to 10.6875. Four closes executed outside
the strict geometry gate but all four lifted and held; 30 profile-relative
unsafe contacts occurred across 14/16 learned runs and remain informational.
The two persistent per-checkpoint batches cleaned up fully.

The independent confirmation used the complementary four held-out source
cells at the same two heights and retained each cell's frozen inference noise.
Teacher twins again passed 8/8. Both policy seeds again held 8/8 (**16/16
overall**), both heights held 8/8, and every band held 4/4. Mean queries were
10.6875 versus 8.5 on the matched 45 mm confirmation cells. One medium/105 mm
close executed outside the strict geometry gate but still lifted and held.
The profile recorded 42 unique unsafe contacts across all 16 monitor-only
runs; this is descriptive and is not a research-selection or hardware gate.
Both persistent sessions shut down cleanly with no post-terminal query. This
confirms increased start height within the tested range and authorizes the
next one-axis yaw discovery, not a training or production claim.

That nonzero-yaw discovery is now complete and maps a capability boundary.
Exact-cell teacher twins closed and lifted 8/8. The two learned policies held
9/16 overall (4/8 and 5/8), with a sharp sign asymmetry: all eight `-10 deg`
starts held, while only one of eight `+10 deg` starts held. Six of the seven
failed positive-yaw runs ended in 12.38-31.57 mm TCP-realization errors; the
remaining run reached 40 queries without closing. All eight positive-yaw
runs nevertheless commanded the correct yaw direction on query 0, so this is
not supported as a simple sign-prediction failure. It is currently classified
as an interaction between unseen yaw, coupled learned translation/yaw targets,
and physical realization. One close violated the strict execution-time gate,
one redundant close occurred, no setup was invalid, and no post-terminal
query occurred. The 30 profile-relative unsafe contacts remain informational.
The yaw result is not independently confirmed; the next orthogonal diagnostic
was workspace-boundary location at zero yaw and the standard 45 mm height.

Workspace-boundary discovery and independent confirmation are now complete.
Each panel used eight points spanning every compass sector of the perimeter of
the already-eroded feasible region. Teacher twins were 8/8 in each panel, and
both B2/O3 policies were 8/8 in each panel (**16/16 discovery and 16/16
confirmation**). Every band was 4/4 and every perimeter sector 2/2 in both
panels. Mean queries were 8.5625 and 8.5. Neither panel had an execution-time
premature close, redundant close, invalid setup, or post-terminal query. The
profile reported 28 unique unsafe contacts across 15/16 discovery rollouts and
27 across all 16 confirmation rollouts; these remain informational. The
confirmation used complementary source geometries, new perimeter locations,
restoration seeds, and inference noise. This supports workspace-position
robustness only inside the prequalified eroded region. The next independent
axis was lighting nuisance with geometry, yaw, height, camera poses, and
dynamics fixed.

Lighting-only discovery and its bounded independent confirmation are now
complete. Discovery used fixed dim/warm and bright/cool profiles on four
matched sentinel geometries while retaining materials, cameras, geometry,
physics, checkpoints, and inference noise. Teacher twins were 8/8 and the two
policies were 8/8 each (**16/16 overall**); both lighting variants were 8/8.

Confirmation used the complementary four geometries and their different
scene/start and inference seeds. The policies held **15/16** (7/8 and 8/8),
with bright/cool 8/8 and dim/warm 7/8. The sole learned-run miss stopped at
query 2 because MoveIt `compute_ik` returned no response; it is an executor
service tail, not a demonstrated wrong visual prediction. The privileged
teacher was 7/8 and failed the same inner dim/warm cell on one retained repeat,
while its bright twin and both learned runs held. The frozen predeclared
decision therefore remains `lighting_confirmation_teacher_feasibility_not_confirmed`.
The additive adjudication does not rewrite that decision: across discovery
and confirmation the policies held **31/32**, and no visual-policy lighting
boundary was observed in the tested range. Proceed to a materials-only axis,
while retaining the teacher and planner tails as evidence. Contacts remain
informational.

Block-material discovery and independent confirmation are now complete. The
teacher twins were **8/8 in both panels**, establishing that the red-matte and
pale-gray-matte renders were physically feasible. Discovery was learned
**14/16** (7/8 per training seed), but confirmation fell to **11/16**, split
4/8 and 7/8 by policy seed. Confirmation was red 7/8 and pale gray 4/8;
combined across both panels the variants were 15/16 and 10/16. Four of the
five confirmation misses stopped on 17.9-48.0 mm TCP-realization/tolerance
errors after learned three-waypoint chunks, and one closed without lifting.
This is a replicated block-appearance robustness boundary with substantial
training-seed dependence, not proof that every failure was purely perceptual.
Contacts remain informational. Later one-axis panels continue diagnostically;
the next axis changes only background appearance.

Background-appearance discovery is complete. It changed only the wall to
fixed dark slate or warm cream while restoring standard block material and
holding lighting, cameras, geometry, and physics fixed. After one preserved
privileged-teacher physical retry, teacher feasibility was 8/8. Both policy
seeds held 8/8 (**16/16 overall**), each wall variant held 8/8, and every band
held 4/4. This points to target-object material as the more specific visual
weakness. Independent background confirmation is authorized.

Independent background confirmation also passed: teacher twins were 8/8 and
both policy seeds were 8/8 (**16/16 overall**), with each wall variant 8/8 and
every geometry band 4/4. There were no execution-time close-gate violations
or post-terminal queries. The 43 unique unsafe contacts across all 16
monitor-only rollouts remain informational. Background appearance is
confirmed within this range; bounded camera viewpoint is the next isolated
diagnostic.

Bounded camera-viewpoint discovery is complete. Both overview cameras shifted
together by 35 mm left or right while their targets/FOV and every other factor
were fixed. Teacher twins were 8/8 and both policies were 8/8 (**16/16
overall**); each shift and each geometry band were perfect. Independent camera
confirmation is authorized.

Independent camera confirmation passed at **15/16**, split 7/8 and 8/8 by
policy seed; teacher twins were 8/8. Left shift was 7/8 and right shift 8/8.
The sole miss was an inner/left trajectory-tolerance stop whose mirrored twin
and other-policy counterpart held. This confirms bounded ±35 mm overview
camera displacement within the tested range and authorized the subsequent
zero-shot canonical-Ready diagnostic without implying new training data.

That Ready diagnostic is complete. Teacher twins closed and lifted **4/4**,
whereas the unchanged policies held **0/8**, physically closed 2/8, and lifted
0/8. Every policy run reached the 40-query limit. Query-0 model targets were
4.7 mm on average versus 8.0 mm for the teacher, with mean direction cosine
0.392; full-run shadow divergence was 98.1%. The exact teacher path was about
400 mm long and included a 2.78-degree pitch correction absent from the V5
action. This closes the pre-collection map and makes action representability,
not another zero-shot panel, the next design question.

The existing-checkpoint e3 rerank did not identify a replacement. The 20K pair
held 8/8 development runs but produced five timing flags and used more queries.
The 40K repeat held 7/8; its one failure was an executor stop at 1.72 mm TCP
target error after useful lateral progress. Together with the independent
16/16 confirmation, this is an executor/runtime tail to preserve, not evidence
that another checkpoint displaced the selected pair.

Serial per-checkpoint persistent Isaac evaluation is now reference-parity
qualified for the monitor-only capability ladder. A real fresh-vs-persistent
`A→B→A` control held 3/3 in each arm, matched exact diffusion-noise hashes and
model/cell identities, restored initial TCP within 0.25 mm and joints within
0.0015 rad, and left no containers running. It reduced total wall time by
22.2%. This does not authorize parallel stacks or model hot swapping; the
fresh-per-rollout wrapper remains the rollback. See
[`persistent_isaac_evaluation.md`](persistent_isaac_evaluation.md).

The preceding e2 evidence remains the reason this branch was opened:

The fundamental follow-up is complete, and its e2 result has now received both
a full trace review and a genuinely new matched confirmation. The historical
panel achieved 30/32 monitor-only holds versus 17/32 for e1. The new untouched
panel achieved 29/32 versus 14/32 across the same two policy seeds and 16 new,
balanced in-support cells. Mean policy queries fell from 29.91 to 15.03.
Across the historical and new panels, 43 of 45 row-1-triggered closes were
inside the strict gate and every one held through lift. The two flagged closes
are focused motion/event-horizon consistency risks, not evidence for
suppressing all row-1 events.

The prior e2 research selection was:

```text
decision: promote_raw_e2_as_monitor_only_research_runtime
candidate: B2/O3 40K seeds 20260818 and 20260819
execution: raw fixed e2
matched rollback/control: e1/re-observe
operational fallback: V6-F 015000
production/protected promotion: not authorized
protected recovery collection: not authorized
```

The new e3 selection does not rewrite the earlier hash-bound e2 decision or
make either multirow runtime a protected or production default. The focused
diagnostic and confirmation program in
[`v5_b2_o3_e2_research_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_b2_o3_e2_research_program.md) is now
complete.

Phase 0 of that program is complete. It froze and audited 64 exact e1/e2 runs
and 1,292 genuine query boundaries. The result reproduced the learner-state
countdown defect: of 43 e1 row-1 close predictions without a row-0 close, 36
were teacher-valid at the next boundary, but only 14 advanced and 22
disappeared. It also found a separate e2 runtime-history bug: a close in row 0
followed by row-1 `no_event` is lost because pending history uses only the last
selected row. Forty-two later query boundaries across seven e2 runs therefore
reported an open latch after physical close.

That generic history bug is now repaired and replay-qualified. The runtime
still uses the final selected row for previous-action/event history, but folds
all selected gripper transitions into the persistent latch. The seven exact
affected B2/O3 e2 cases replayed in `monitor_only`: all seven closed, lifted,
and held, total queries changed from 82 to 81, and model-visible latch
mismatches fell from 42 to zero. Four of the new rollouts exercised the exact
row-0-close followed by row-1-`no_event` path, with state32, serialized V5
history, and the runtime latch agreeing at every later query. There were no
premature closes, blocking pre-contact executor failures, or post-terminal
queries. Corrected accounting finds 12 unique unsafe contacts across all seven
replays; those profile-relative observations are informational. The profiler
still reported 69 non-blocking >1 mm
TCP-realization diagnostics versus 70 before; these are not task failures and
remain separately visible. All seven monitor-only runs retained a
counterfactual protected would-stop, so this repair does not qualify protected
or production operation.

The exact restored-state Phase-1 panel is complete. Across 30 runs, valid
future closes advanced coherently eight times, appeared at row 0 under another
noise seed four times, and disappeared 12 times; the historical invalid close
cleared under all three seeds. This confirms learner-state/diffusion countdown
inconsistency without supporting a blanket row-1 block.

The new 64-rollout Phase-2 panel then produced 29/32 e2 versus 14/32 e1 holds.
The paired effect was +46.875 points with a scene-cell bootstrap 95% interval
of [+28.125, +65.625] points and exact paired `p=0.000274658`. e2 was 16/16
and 13/16 by policy seed; e1 was 9/16 and 5/16. Both modes had one strict-gate
premature close and zero post-terminal queries. Corrected raw contact
accounting reports 57 unique unsafe contacts across 27/32 e1 rollouts and 58
across 31/32 e2 rollouts.

No training repair was opened. The three e2 failures separated into policy
drift that never became teacher-ready, one missed teacher-close boundary, and
one executor-tolerance failure. No single learned repair is justified without
an intervention-specific diagnostic, while speculative changes could damage
29 successful trajectories. Contact evidence is descriptive and did not
select this branch. Raw e2 is therefore the completed monitor-only
research selection; e1 remains rollback/control and V6-F remains operational
fallback. Evidence is under
`outputs/analysis/v5_b2_o3_e2_followup_20260818/`.

### Contact-counting erratum

The bounded e2 aggregator previously searched causal-code strings for the
literal text `forbidden_contact`. Actual physical violations are normally
reported as `guard_false_negative` or `planner_scene_model_miss`, with unique
contacts in `runtime_causal_summary.unsafe_contact_count`. The historical
zero-contact claims are withdrawn. New code reports unique contacts, affected
rollouts, and causal-event counts separately and rehydrates old rows from their
hash-linked raw summaries.

This correction does not change the monitor-only hold result. Contact evidence
was useful information in the completed capability program, but it was not a
task-selection or hardware-readiness gate.

## Completed capability map and full-task program

The ordered capability map in
[`v5_b2_o3_e2_capability_expansion_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_b2_o3_e2_capability_expansion_program.md)
is complete. It selected coherent fixed e3, confirmed inference-seed
reliability, mapped the bounded one-axis difficulty envelope, and established
canonical Ready as a separate long-route distribution. Its proposed
Ready-to-lift collection/training phases are now deferred rather than active.

The completed full-task research program is
[`v5_fresh_base_near_contact_pick_place_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_fresh_base_near_contact_pick_place_program.md).
It kept the current near-contact source distribution, extended each genuine
trajectory through transport, placement, one open event, settling, and
retreat, and first trained two policies directly from `lerobot/smolvla_base`.
It reused the proven B2 trainable-module coverage, O3 optimizer recipe, and
coherent fixed-e3 runtime.  The fresh-base pair was strongly seed-dependent,
which opened the predeclared matched continuation from each seed's frozen
lift-only B2/O3 40K checkpoint.  That continuation changed only
initialization; data, normalization, batch order, trainable coverage, optimizer
schedule, runtime, and frozen evaluation cohorts remained identical.

The generic full-task implementation and coherent-e3 v3 contract are
qualified. The frozen 12-cell teacher panel collected and converted 12/12
conditions, passed target visibility, and replayed 12/12 exact full
pick-place traces through the production runtime. The broad pass and bounded
repair rounds accepted all 600 exact conditions after 722 preserved valid
teacher executions, or 83.10%. Validation cell 592 (`inner/-x+y`) completed
canonically on attempt 10. Train cell 273 (`wide/-x-y`) completed on attempt 12
under the single provenance-attested 6x-stiffness/6x-damping repair after the
same candidate passed the exact failed seed and exact-seed control 324. No
condition was substituted or relabelled. The corpus remains below the
descriptive 90% teacher-certification threshold, but ordinary teacher failures
do not invalidate successful full-task labels. Phase-2 streaming conversion
passes 600/600 with zero rejections and 15,344/3,640/3,554
train/validation/test query samples.

The fresh-base 40K pair completed the sealed full task in **18/96** and
**66/96** rollouts and retained the lift sentinel in **1/4** and **4/4**.
Its durable decision remains
`fresh_base_failed_but_b2o3_warm_start_authorized`.  The matched warm-start
pair historically reported **78/96** and **74/96** sealed test rollouts, or
**152/192 (79.17%)** combined, with aligned/inner/medium/wide rates of
79.17%/83.33%/66.67%/87.5%.  It retained lift at **4/4** and **3/4**, and
completed the restored placement tail in **11/15** and **13/15** valid runs.
Those 96-rollout rates used strict termination on an ordinary Robot API final
joint-tolerance miss. Both warm-start checkpoints have now been rerun on the
exact same 32 cells and three inference-seed bases under current
measured-progress continuation and corrected task-outcome precedence. Seed
20260818 completed **79/96 (82.29%)** and seed 20260819 completed **74/96
(77.08%)**. Their exact paired comparison was 62 both-success, 5 both-failure,
12 seed-20260819-only successes, and 17 seed-20260818-only successes
(`p=0.4583`). Zero-margin placement scores were 81/96 and 74/96. The bounded
decision remains `warmstart_full_task_learned`.

The full-task reporter now scans raw execution rows and scores footprint reach
independently of release. It finds 2 and 6 terminal executor failures, not the
legacy verdict-derived zeroes, and strict footprint reach in 91/96 and 86/96.
After excluding executor stops, every lift-without-release failure in both
panels emitted horizon-3-only open without ever advancing it to row 0 (8/8 and
11/11; persistent for 8/8 and 10/11). Horizon-3 events also appear in many
successes, so the defect is unstable adjacent-query countdown, not that row-3
intent should be blocked.

A matched current-query event control has now tested that hypothesis directly.
It retained the seed-20260818 B2/O3 initialization, 10K training order,
coherent-e3 motion targets, optimizer recipe, and row-0-to-row-2 execution, but
supervised and executed gripper events only at row 0. Across three held-out
teacher-path inference seeds it improved open F1 from 0.9581 to 0.9946, held
close F1 effectively flat at 0.9658 versus 0.9695, and reduced false current
transitions from 0.2799% to 0.0869%. Motion metrics were unchanged.

That improvement did not transfer into better learner-state task completion.
The original 10K baseline was rerun under the same current soft-failure-
continuation runtime and completed 6/16. One of 16 treatment identities was
setup-invalid; on the 15 common valid identities the baseline completed 6/15
and the treatment 3/15. Both reached the destination zone 8/15, but the
baseline released 7/15 while the treatment released only 3/15. The treatment
closed and lifted 15/15. In each of its five zone-reaching failures, open was
absent at every horizon rather than remaining parked at row 3. The matched
baseline still produced 43 h3-only open queries, persistent within eight
rollouts, yet completed twice as many common-cell tasks. The frozen decision is
`no_demonstrated_closed_loop_gain_from_current_query_event_control`; no
checkpoint is promoted. The h0/h3 ambiguity is real, but the dominant remaining
problem is recognition/generalization on learner-visited placement states.
See [`v5_current_query_event_control.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_current_query_event_control.md).

A subsequent no-training runtime control is complete (2026-09-05). On six
failure-enriched matched identities, the existing pick-place warm-start 40K
checkpoint (seed 20260818) completed 3/6 with coherent e3, 5/6 with
pose-anchored pending-open e3, and 6/6 with coherent e4. Mean query counts were
50.50 / 42.33 / 26.33. Both placement margins give the same counts. E4 executed
all six closes and five opens from h3, with no execution-time close-gate
violation or terminal executor failure. Contacts remain descriptive.

The pending control opened in all six cases but placed one block 164 mm away
from its intended destination. All four pending interventions fired within
their original query, so the live result demonstrates event lookahead, not
cross-query retention. All four actual-event history receipts were verified.
E4 is the strongest bounded follow-up candidate; no default runtime or
checkpoint promotion has occurred. This selected six-case diagnostic is not
a population success-rate estimate, and e4 changes motion/close timing as well
as release execution. See
[`v5_pending_open_runtime_control.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_pending_open_runtime_control.md).

The subsequent balanced new-scene confirmation is complete (2026-09-06):
24 new matched identities, six per aligned/inner/medium/wide band, one unchanged
pick-place warm-start 40K checkpoint (seed 20260818), 48 valid rollouts.
Coherent e3 completed **19/24** versus coherent e4 **22/24**, or **19/24 versus
23/24** without the extra 5 mm placement inset. Strict band counts were
4/6, 4/6, 5/6, 6/6 for e3 and 5/6, 5/6, 6/6, 6/6 for e4. Mean consumed
queries fell from 43.79 to 29.21; among the 17 common strict successes they
fell from 39.82 to 27.53. Five identities succeeded only with e4, two only
with e3. The strict paired difference is +12.5 points, but its bootstrap
95% interval [-8.33, +33.33] includes zero: treat the task-rate advantage as
promising bounded evidence, not a proven population gain.

Every e3 failure emitted h3-only open without advancing it to h0; four had
no terminal execution failure, while the fifth had a preceding 89.46 mm
transport realization error and later IK failure. E4 completed all five.
E4's misses were a 0.229 mm violation of the extra placement inset (zero-margin
physical success), and an early arm realization miss followed by a queued h3
close at bad measured geometry, partial lift, divergence, and later IK failure.
The latter reveals an existing continuation detail: the current soft-failure
path can still execute a queued gripper command before re-observation. Do not
summarize this as always holding and immediately re-querying, or as proof that
all h3 closes should be blocked. Two e4 close-gate violations, one redundant
close, and eight redundant opens remain diagnostics. Both arms had one terminal
planner/executor failure; neither had a latch-history mismatch or actual safety
stop. Contact evidence remains informational. No default, checkpoint, event
threshold, or continuation policy changed. E4 is the stronger bounded full-task
runtime candidate; see [`v5_coherent_e3_e4_confirmation.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_coherent_e3_e4_confirmation.md)
for frozen identities, raw causes, statistics, and final cleanup evidence.

The requested original-96 coherent-e4 rerun is also complete (2026-09-06),
using the same warm-start seed-20260818 40K checkpoint and exact original
32 cells x three inference bases. Compared with archived corrected e3,
strict success improves **79/96 to 92/96**, and zero-margin success **81/96
to 93/96**. Aligned/inner/medium/wide counts change from 19/22/15/23 out of
24 to **22/23/23/24**. Mean queries fall 42.70 to 27.94; among 77 common
successes, 38.48 to 26.74. Fifteen identities improve and two regress; the
scene-cluster strict-effect interval is [+7.29, +20.83] percentage points.
An 18-source-anchor sensitivity analysis agrees. This is reused-benchmark,
archived-versus-new evidence, not an independent sealed population claim.

E4 executes the first open at h3 in **91/96** cases, and every rollout issues
open. Seven of the eight prior non-executor no-release failures now complete
strictly; the other loses its grasp earlier. All four prior no-close cases
complete. E4's four misses are two early grasp losses, one MoveIt allocator
crash after correct placement but before retreat, and one 1.593 mm violation
of the extra placement inset (zero-margin success). Retain the crash as an
end-to-end failure with infrastructure attribution. All 13 failed setup
attempts are retained; every original identity has a valid rollout.

Soft continuation remains enabled: e3 used it 13 times in four runs, e4 zero.
Terminal planner/executor counts are two versus one; latch mismatches and
actual safety stops are zero. E4 still has two successful strict-Z-gate
warnings, 22 redundant closes, and 40 redundant opens. Unique profile-relative
unsafe-contact counts are 176 versus 178, so do not infer improved physical
safety from improved task success. E4 changes motion and event timing jointly;
the result supports an execution-horizon bottleneck, not a newly learned
event-countdown ability or an automatic runtime-default change. All 20,343
request-image checks, 2,666 paired noise hashes, frozen-source validation,
239 tests, and final cleanup passed. See
[`v5_coherent_e4_original96.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_coherent_e4_original96.md).

The earlier zero-retreat reports were derived-metric errors.  The v1 scorer
mixed base-frame TCP positions with world-frame block positions.  The v2
scorer converts both into `panda_link0`, stops the task verdict at the first
genuine stable release plus retreat, and retains post-completion executor and
contact evidence separately.  Phase-6/7 derived rows and decisions were
regenerated from unchanged, hash-matching raw summaries without new Isaac
rollouts.  This correction changes the measured task outcome, not the policy
predictions or physical executions.

A strict per-group 2 mm robot-API TCP completion candidate was rejected in a
real three-cell probe: missing cell 273 stopped in transport at 12.14 mm, and
known-success control 324 regressed at 19.71 mm; cell 592 had two setup-invalid
restores. The strict metadata has been removed. A narrower exact-final-joint-
tolerance retry was then tested on the same identities and withdrawn because
it activated zero times. Cell 273 instead stopped with 76.13 mm remaining and
43.81 mm selected-group endpoint error, while control 324 stopped after late
7.36 mm stagnation. Cell 592 completed the full pick-place task on its first
valid setup in 161.07 seconds. This supports one more canonical 592 attempt
under the original selected-path behavior, not retaining the unexercised
retry. The cumulative cap is predeclared at 10 valid executions and 21 setup
attempts per missing identity, allowing one new valid execution and three
setup restores. Cell 592 passed that canonical increment. Cell 273 instead
failed for the third consecutive attempt on the exact final-joint-tolerance
response near transport groups 12--13. A generic retry is now available only
behind a default-off diagnostic flag. It requires measured selected-path
progress, rejects every other execution error, and records each intervention.
No attempt 11 is authorized until an isolated exact-seed replay demonstrates
that behavior. The replay used the exact episode seed but regenerated a
different cuMotion path, invoked the retry zero times, and stopped on genuine
31.39 mm selected-path stagnation. It therefore did not authorize attempt 11.
The default-off diagnostic remains available, but canonical collection behavior
is unchanged. An exact audit of the preserved attempt-8/9/10 command traces
then rejected the retry in all three cases: the final commands moved 30--67 mm
away from their selected path endpoint. Attempt 10 shows joint-1 error growing
to 0.075 and 0.122 rad across the last two transport commands with no nonzero
fixture/rail collision. The first command still passed the historical 0.10-rad
generic joint tolerance. That tolerance is now explicitly forwardable for a
separate bounded diagnostic, while its canonical default remains unchanged.
The bounded diagnostic rejected tolerance tightening alone but passed the
exact failed cell and an exact-seed known-success control with the same 6x
stiffness and higher 6x damping. This authorized one provenance-attested
canonical repair of cell 273, not a global drive-profile promotion. Attempt 11
failed late transport; attempt 12 passed the complete pick-place-retreat
sequence. New episodes record their exact drive, tolerance, and settling
configuration.
Phase-3 export uses explicit immutable hardlinks for images to avoid
duplicating the roughly 29 GB canonical corpus; native LeRobot materialization
is still independently validated. The original whole-corpus converter was
OOM-killed while retaining more than a million passive-image records; the
streaming replacement stayed below 400 MB RSS, reuses a hash-attested export,
and hashes only genuine query/oracle image references. The prior
canonical-Ready design remains valid future evidence but is not the current
collection target.

The other fundamental branches retain their recorded outcomes: the bounded
RGB-D point regressor regressed held-out/fresh query-0 behavior, and the
bounded knowledge-insulated X-VLA action path failed heterogeneous
memorization. Live DAgger and policy RL were not opened.

## Current decision

The frozen fundamental-program decision was:

```text
no_promotable_candidate_in_fundamental_program
```

The established bounded near-contact baseline is the matched warm-start
full-task 40K pair under coherent e3 and `monitor_only`. The latest e4
comparison makes e4 the stronger tested candidate for warm-start seed 20260818,
without changing global defaults or the other seed's runtime. The original
B2/O3 40K pair remains the lift-only initialization/control, and V6-F `015000`
remains the operational fallback. This result does not authorize protected
recovery collection, hardware deployment, Ready-state training, broad DR, or
policy RL.

A matched GUI replay exposed a test-time scoring/execution bug rather than a
task failure. A wide test cell first stopped on a recoverable Robot API final
joint-tolerance warning; the same exact cell, model, and inference seed
continued from the measured state and completed stable placement and retreat.
The profiler nevertheless left its top-level verdict as `execution_failure`.
Monitor-only learned-policy evaluation now defaults to measured-progress soft
continuation, publishes a measured-state hold after the miss, counts every
intervention, and gives the precise full-task physical scorer precedence over
an earlier recovered warning. Protected recovery mining remains strict.

This continuation is deliberately narrow. It applies only to the ordinary
final-joint-tolerance response after at least 2 mm of measured TCP motion.
Planning, gripper, no-progress, runtime-safety, and protected-mode failures
remain terminal. Reports must retain recognized, continued, and terminal
counts plus the number of affected rollouts; a recovered warning is not erased
when the later physical task succeeds. A queued gripper transition can still
execute after a continued arm miss before re-observation; do not summarize
continuation as an unconditional immediate re-query.

The Phase-3 capability map is now complete. It confirmed the bounded XY,
height, workspace, lighting, background, and camera-shift axes, while finding
replicated limitations for positive yaw and block material. Its final
canonical-Ready zero-shot panel held the robot at one exact Ready pose and
varied four unseen block/tray locations. Teacher twins were **4/4**, but the
unchanged B2/O3 policies were **0/8** (0/4 each), with 2/8 physical closes and
no object lift. Mean initial/best/final XY errors were 130.1/95.2/142.6 mm;
shadow-teacher meaningful divergence was 98.1%. The block was visibly present
in the query-0 cameras, so this is a long-route/action-distribution boundary,
not evidence that the scene was infeasible or the object absent.

The teacher's Ready path also changes TCP pitch by about 2.78 degrees, while
the current V5 action exposes translation plus yaw only. The matched
orientation-semantics oracle control is now complete. Across the same four
canonical-Ready cells, planner-owned canonical grasp orientation and explicit
full-6-DoF teacher targets both closed and lifted **4/4**. Their 16 decoded
pose targets matched exactly, and realized orientation error was essentially
the same (maximum about 0.165 degrees). An audit of all 600 continuous-workspace
episodes found 51,457 planned-target records and one unique target orientation:
the canonical gripper-down quaternion.

The selected Ready design therefore keeps canonical grasp roll/pitch
planner-owned and leaves yaw in the learned action. This removes two constant
outputs without changing the teacher pose or physical path. It is an
orientation-contract decision, not authorization to collect or train the
Ready corpus. Ready is deferred while the planned fresh-base program tests
the complete near-contact pick-and-place sequence first.
The exact historical scope and metrics are in
[`v5_generalization_fundamental_final_handoff.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_generalization_fundamental_final_handoff.md);
the phased historical plan is in
[`v5_generalization_fundamental_next_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_generalization_fundamental_next_program.md),
the completed e2 evidence is in
[`v5_b2_o3_e2_research_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_b2_o3_e2_research_program.md), and the
completed capability map is in
[`v5_b2_o3_e2_capability_expansion_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_b2_o3_e2_capability_expansion_program.md).
The completed full-task successor is
[`v5_fresh_base_near_contact_pick_place_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_fresh_base_near_contact_pick_place_program.md).

A successor research program is now complete. It began with a corrected
state20 X-VLA planned-path diagnostic on the same frozen data and evaluator.
Phase 1A data/runtime parity is complete: all frozen splits converted with
verified counts, the real 10-step GPU smoke exported and reloaded, and seeded
sidecar inference was deterministic. The first Phase 1B rank-8 run was
underexposed at 3,000 sample presentations. A fair 12,000-presentation repeat
improved direction from 82.8% to 93.8% and event F1 from 0 to 0.933, but its
2.96 mm median target error still failed the 0.75 mm memorization prerequisite.
The one predeclared rank-16 all-linear capacity repair reached 98.4% direction,
perfect averaged event F1, and zero averaged false closes, but missed the
frozen target-error gate at 0.760 mm versus 0.750 mm. More importantly, its
aligned-group median remained 4.14 mm, p90 was 6.19 mm, and individual
diffusion seeds remained variable. Phase 1 is therefore closed without the
long two-seed X-VLA screen. Phase 3 then implemented a Cartesian-primary,
planned-joint-auxiliary action representation and passed the exact real
cuMotion/Isaac oracle gate on all four aligned/inner/medium/wide traces. The
matched hybrid source/native roots are also complete with the unchanged
10,305/2,546/2,633 train/validation/test observations and the same frozen
80-example, five-phase order. Contract, loader, sidecar, and history tests pass.
The first hybrid training attempt caught a silent inherited-config defect:
SmolVLA was slicing the 12D dataset loss to the old 5D policy action feature.
The loader now binds the policy action width to the dataset, and a real 12D
save/reload/inference smoke passes. The invalid 5D-truncated run is preserved
and excluded; corrected training uses a versioned output path.
The corrected matched memorization control is complete. Both arms used the
same 80 observations, frozen order, B2/O3 recipe, seed, 3,000 updates, and
12,000 sample presentations. The Cartesian arm passed with 0.698 mm mean and
0.581 mm median target error, 100% eligible direction accuracy, and event F1
1.0. The 12D hybrid arm passed with 0.655 mm mean and 0.558 mm median Cartesian
target error, 100% eligible direction accuracy, event F1 1.0, and 0.745 mm
mean auxiliary-joint FK error. The hybrid was not uniformly better by phase:
it improved close and both lift cohorts, was similar on descend, and was worse
on aligned observations. This proves capacity and wiring, not generalization.
The matched full comparison is now complete. Both arms used 10,305 training
observations, 40,000 presentations, 10,000 updates, and seed `20260818`.
Cartesian versus hybrid results were 98.16% versus 98.11% nominal direction,
87.50% versus 81.25% fresh query-0 direction, and 73.29% versus 71.36%
learner query-1+ direction. Learner query-1+ endpoint error also worsened by
2.34%, and the hybrid's 6.48 mm auxiliary FK error exceeded the frozen 4 mm
limit. The hybrid preserved nominal/event behavior but failed learner-state
improvement and auxiliary-FK gates. Its repeat seed and physical panel were
not opened; Phase 3 is closed as
`close_hybrid_action_representation_branch`.

Phase 2's genuine two-query visual-history control is complete and closed.
The implementation used real prior selected query boundaries in both training
and deployment, passed a real five-image CUDA save/reload/inference smoke, and
memorized the frozen heterogeneous set. On the full matched first seed it
preserved nominal behavior, but fresh query-0 direction fell from 87.50% to
77.08% and endpoint error worsened from 7.243 mm to 7.980 mm. Learner query-1+
direction fell from 73.29% to 71.15%, while endpoint error changed from 6.366
mm to 6.442 mm with a paired interval containing zero. It failed both query0
preservation gates and the defining query1+ improvement gate. No repeat seed
or physical panel is authorized for this design.

Phase 4's proper on-policy aggregation control is complete and closed. The
DAgger arm learned the exact 169 added learner boundaries (direction 82.44%
to 93.78%; target error 5.389 to 4.122 mm), but did not meet the transfer gate
on 206 whole-cell holdouts. Query-1+ direction improved only 3.60 points and
its source-bootstrap interval included zero; endpoint error improved 9.11%,
below the frozen 10% threshold. Nominal endpoint error regressed 6.13%.
Decision: `close_on_policy_aggregation_exact_state_only`. No repeat seed,
physical panel, or live DAgger round was opened.

Phase 6 is complete and closed. Its first no-training audit replayed 75 existing
controlled renders through both locked B2/O3 seeds. The target is visible and
both policies react in the correct image-conditioned direction on 84.38% of
5-10 mm shifts, with median cosine near 0.94. Yet absolute direction was only
62.5% for one seed, and the policies failed at least one rerender or
same-relative-geometry workspace-invariance check. The frozen classification
is `mixed_spatial_representation_failure`. The selected bounded branch is a
matched object-local representation control, with targeted visual diversity
only if nuisance sensitivity remains afterward. See
[`v5_generalization_next_research_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_generalization_next_research_program.md).

The matched object-local control qualified and completed its first full
offline comparison. Its derived roots contain 10,305/2,546/375 train/validation/learner
observations with exact action identity, exact transformed-state identity, and
zero sampled image mismatches. The checkpoint contract carries the full
camera crop, color mask, and relative-state transform, and the live ROS path is
pixel-identical to offline materialization. On the frozen 16-origin
memorization set it reached 100% eligible direction, event F1 1.0, zero false
closes, and 0.688 mm mean target error after 3,000 updates. A real production
sidecar smoke was deterministic. In the valid matched-seed comparison,
fresh-query0 direction fell from 87.50% to 83.33% and mean target error
worsened from 7.243 to 7.477 mm. Query-1+ direction changed from 73.29% to
72.68% and mean error from 6.366 to 6.451 mm. Nominal and event non-regression
passed, but the defining fresh-query0 improvement gate failed. Decision:
`close_object_local_representation_branch`. No repeat seed, physical panel,
targeted visual-diversity collection, or promotion is authorized.

Phase 5's final environment prerequisite is also complete and closed. A
qualification-only bounded contact profile was derived from successful oracle
evidence while leaving the original protected profile unchanged. The
implementation fixed mixed expected/forbidden step evidence, cross-goal
contact carry-over attribution, a missing declarative alignment context, and
lost gripper-event intent through planning. In the final real Isaac replay,
the exact teacher still produced a query-correlated 0.05442 N·s finger-rail
impact above the frozen 0.02 N·s cap at step 8. It stopped before close/lift
and returned `-8.097`, below no-op (`-1.021`) and premature close (`-3.020`).
The controlled unsafe trace remained a forbidden-contact terminal, reset and
reward replay checks passed, and no monitor-only safety stop was requested.
Decision: `close_rl_environment_and_policy_rl_branch`. No tiny flow-policy
screen, ReinFlow integration, or other policy RL ran.

The tested bounded successor implementations therefore end at:

```text
no_promotable_candidate_among_tested_bounded_implementations
```

Do not repeat those exact bounded implementations. Their broader method
families are not declared exhausted. The completed e2 program diagnosed and
confirmed the fixed-e2 result and deliberately left event/horizon learning
unchanged because no single repair was causally selected. Broad collection,
unqualified online RL, and protected
recovery mining remain unauthorized.

The preceding practical V5 generalization program had completed through its
untouched Stage 7 final panel with:

```text
generalization_program_candidate_not_demonstrated
```

The locked B2/O3 policies demonstrate useful unrestricted, in-support task
behavior, but not seed-equivalent, wide-geometry, or protected behavior. That
program did not promote either checkpoint. The later fixed-e2 result now
promotes the pair only as the active monitor-only research candidate; it still
does not authorize production/protected use, broad recovery collection, or
V6-H.

Detailed evidence:

- [`v5_generalization_program_final_handoff.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_generalization_program_final_handoff.md)
- [`v5_practical_generalization_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_practical_generalization_program.md)
- `outputs/analysis/v5_generalization_foundation_20260804_d2f6f39/`

## Completed closed-loop research program

The bounded phased follow-on has now completed:

```text
shared nominal/query0/query1+ evidence freeze
  -> no-training weight-space diagnostics
  -> frozen action-support audit
  -> matched planned-joint-subgoal control
  -> RL environment/reward/reset qualification
  -> evidence-selected DSRL, RL Token, or full flow-policy RL branch
  -> locked confirmation only after a bounded candidate win
```

The final outcomes are in
[`v5_closed_loop_generalization_research_final_handoff.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_closed_loop_generalization_research_final_handoff.md).
The implementation order, acceptance rules, and conditional alternatives are
preserved in
[`v5_closed_loop_generalization_research_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_closed_loop_generalization_research_program.md).

No RL training, broad collection, protected recovery mining, or checkpoint
promotion is authorized by this result.

Phase 0 is complete and qualified at:

```text
outputs/analysis/v5_closed_loop_generalization_research_20260812/phase0/
```

It froze 2,591 nominal observations per policy and all 375 learner-rollout
boundaries with exact request-image hashes. It reproduced the 50.0% fresh
query-0 and 59.0% query-1+ direction results. Its paired transition analysis
found 84.8% direction correctness within 0-2 mm of the previous teacher target
but only 30.1% above 8 mm. This supports off-manifold degradation while also
confirming that fresh-start generalization is independently weak. Phases 1 and
2 can now use this exact evaluator.

Phase 1 is complete. All 23 compatible B2/O3 source and weight-space
candidates passed deterministic CUDA reload, but no soup, selective
VLM/vision restoration, or whole-model WiSE-FT control passed the combined
nominal/fresh-query0/query1+ gates. The decision is
`close_finetuning_damage_branch`; no short development panel or retraining was
authorized.

The hash-bound Phase 2 action-support audit is complete. It reuses SmolVLA's
prefix cache across 64 request-local noise draws and distinguishes exact
teacher-compatible actions from alternative task-useful actions that pass the
production declarative kinematic preflight. Real CUDA scalar cached inference
is exactly equal to ordinary production inference for identical request-local
noise on both locked policies; multi-draw BF16 batching drift is recorded
independently. Both policies failed the frozen DSRL gate: fresh-query0
useful-safe support was 50%, query1+ support was 40.7%, the alignment phase was
only 27.8%/35.2%, and best-of-64 endpoint reduction was 27.6%/28.3% rather than
the required 30%. The decision is `dsrl_support_not_demonstrated`.

The companion Phase 2B readout fits only the original training split, selects
ridge regularization only on nominal validation, and opens learner labels only
after freezing the head. Both locked policies failed its frozen gate. Seed
20260818 did not improve fresh-query0 direction and seed 20260819 gained only
6.25 points while worsening endpoint error; query1+ improvements were 0.9 and
2.45 points with event regressions. The combined Phase 2 decision is
`neither_action_support_nor_frozen_representation_signal_demonstrated`.
Neither DSRL nor RL Token is selected and no RL training is authorized.

Phase 3 conversion/runtime infrastructure is also in place. The matched
action-only control retains identical images, state32, indices, and one-real-
row h4 padding in both arms. It accepted 10,305 train, 2,546 validation, and
2,633 test boundaries after symmetrically rejecting stored joint-path targets
whose FK endpoint differed from the Cartesian target by more than 1 mm. No
training has started. The v4 matched roots correct a discovered bookkeeping
bug: each genuine one-row sample is now declared as its own episode/frame;
the actions, images, accepted indices, and lineage are byte-identical to the
earlier conversion. Pre-oracle review fixed the joint-specific e1 selection,
cuMotion planning timeout, and Cartesian state32 history reconstruction at the
next query. A shared 80-observation, five-phase memorization cohort and four
complete oracle traces are frozen. All six native roots passed real Docker
loading. Exact joint-target oracle replay succeeded for aligned, inner, and
medium traces, including physical close and 72-77 mm hold-through-lift, but
the wide diagonal trace contacted the fixture and failed robot-API tracking
before close in two consecutive runs. A false negative in the first grasp
score was fixed: the scorer had summed two 0.022 m finger positions and
compared the 0.044 m total with a per-finger threshold. The corrected,
hash-bound result is still 3/4 against the predeclared 4/4 requirement:
`planned_joint_oracle_replay_not_qualified`. Phase 3 memorization and matched
training are not authorized; the current planned-joint runtime branch is
closed before learning.

Phase 4's pure realized-outcome core passes scripted reward, terminal, replay,
invalid-infrastructure, no-op, expected-contact, planner/executor-failure, and
forbidden-contact tests. The real two-reset check also passes the frozen
physical limits: 0.226 mm TCP difference, 0.000401 rad maximum joint
difference, and negligible block/gripper difference.

The real environment nevertheless did not qualify. The exact aligned teacher
trace produced a 0.002255 N·s right-finger/fixture-rail contact at query 9,
before close and lift. Because the generic bounded contact calibration was
never completed, the current profile correctly keeps this event forbidden.
The teacher was terminalized and scored below no-op and premature-close
controls. Controlled unsafe terminal behavior, exact reward replay,
monitor-only non-enforcement, and cleanup all passed. DSRL and RL Token had
already failed their Phase 2 evidence gates, so no RL branch was run.

## Runtime mode policy

Physics observation and enforcement are separate choices:

| Purpose | Required mode |
| --- | --- |
| Nominal teacher collection | `monitor_only` |
| Normal learned-policy evaluation | `monitor_only` |
| Teacher correction from a trusted recovery boundary | `monitor_only` |
| Learned-policy recovery mining/error-state extraction | `protected` |
| Explicit safety acceptance | `protected` or the declared diagnostic mode |
| Low-energy contact diagnosis | `diagnostic` |
| Explicit paired parity control only | `off` |

`monitor_only` keeps complete PhysX and causal evidence but never blocks a
command, requests a safety stop, or turns a rollout into trusted recovery.
`protected` stops at the first primary causal failure and can select only the
last complete collision-free query boundary. Do not pool task rates across
these modes.

The default policy-quality executor is V5 `row_by_row`. Spatial-subgoal
checkpoints use their metadata-selected `spatial_subgoal` e1/re-observe path.
The locked B2/O3 fixed-e2 candidate is an explicit monitor-only research
override; it is never inferred silently from the existing checkpoint metadata.
`final_pose_legacy` and waypoint modes remain executor diagnostics.

See
[`runtime_safety_and_causal_attribution.md`](/home/nir-sassy/SAIL/PandaSim/docs/runtime_safety_and_causal_attribution.md).

## Active contract

The active ROS wire contract is V5:

```text
schema: pandavla_smolvla_v5_local_interaction
observation: wrist/local RGB plus state32
action: h4 x 5
row: dx_local, dy_local, dz_local, dyaw, gripper_event
```

New sequential-transition data uses:

```text
action_label_semantics: pandavla_v5_realized_transition_h4_v1
chunk_semantics: four_sequential_control_intervals
history_semantics: recorded_boundary_transition_v1
gripper_event_semantics: single_transition_latched_v1
```

Each action row is a genuine boundary transition, not a remaining goal
residual. Complete h4 samples cannot cross episode, provenance, rejected
interval, or replacement boundaries. A grasp contains one close transition;
later closed/lift rows carry event `0` and latch true.

The experimental planned-path contract keeps the V5 wire shape but uses
collision-aware spatial targets and e1/re-observe execution:

```text
pandavla_v5_planned_path_spatial_subgoal_h4_v2
```

Never mix legacy residual labels, corrected realized transitions, or
planned-path targets in one dataset/checkpoint. See
[`smolvla_v5_local_interaction_contract.md`](smolvla_v5_local_interaction_contract.md)
and [`v5_spatial_subgoal_contract.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_spatial_subgoal_contract.md).

## Validated infrastructure

### Asynchronous collection

The V5 asynchronous collector uses source-stamped caches and ordered background
persistence. Its production cadence is 5 Hz (`control_dt_sec=0.2`) with
calibration hash:

```text
3fe10dea7bdf3fbc71a68843d1e9f9e89a8ae55cafd6647bccb58faaf53c97bb
```

The confirming soak captured 3,509/3,509 coherent boundaries over 2,231
seconds with no queue, ordering, duplicate-stamp, or writer fault. Fresh data
must carry the calibrated cadence manifest. Historical data with unavailable
capture timing remains explicitly timing-unverified.

See [`v5_async_collector.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_async_collector.md).

### Isaac execution

Disassembly wrappers use the versioned `precision_v1` arm-drive profile.
Generic Isaac launches retain `asset_default`; set
`PANDAVLA_ISAAC_ARM_DRIVE_PROFILE=asset_default` for rollback. cuMotion plans
and `panda_robot_api` executes. Learned policies never publish directly to
controllers.

Spatial-subgoal execution completes one fixed absolute TCP target with bounded
replanning before re-observation. Strict TCP realization warnings remain
reported separately from task outcome and contact evidence.

See [`isaac_sim_backend.md`](/home/nir-sassy/SAIL/PandaSim/docs/isaac_sim_backend.md).

### Dataset state

The continuous-workspace collection is frozen and complete:

```text
outputs/analysis/v5_continuous_workspace_collection_20260728_155657/
```

It contains 600 qualified monitor-only teacher episodes across 120 tray
anchors, with balanced radial bands and directions. The corrected planned-path
V2 conversion accepts 560/600 episodes, 15,708 rows, and 14,028 complete h4
windows.

Historical conversion salvages 295/387 episodes, 9,145 transitions, and 3,268
complete h4 samples. Those rows are `physics_unobserved` and have no measured
capture clock; they may be ordinary qualified nominal data but never trusted
recovery.

V6-F/V6-G datasets and checkpoints are immutable legacy residual-label
artifacts. The V6-G prepared root is ineligible for reuse because its combined
non-original share, executor-blocked lineage, and reset-history assumptions
violate the corrected audit rules.

## What the completed generalization program established

The program followed the task-independent trust ladder before opening final
test cells:

1. Corrected-V2 ordering, frames, history, h4/e1 semantics, loader, and
   evaluator passed.
2. An exact analytic target controller completed close/lift/hold on 12/12
   development cells through the production runtime.
3. Controlled renders showed that task geometry survives image preprocessing;
   total visual blindness is rejected.
4. All tested adaptation families memorized the same heterogeneous tiny cohort
   through save/reload and real sidecar inference.
5. B2 module coverage was selected over action-only adaptation.
6. O3 cosine training (`2e-4 -> 2.5e-5`) was selected over constant-LR
   controls.
7. The tested ACT configuration did not show a reliable advantage.
8. More unique origins helped physical performance; longer training strongly
   improved offline metrics but not physical behavior consistently across
   seeds.

The remaining learned-policy issue is conditional closed-loop action mapping.
On nominal held-out observations, both locked policies were near 98.2%
direction accuracy with about 1.33 mm mean target error. On genuine
learner-visited query-1+ states, direction fell to 60.5% and 57.6%, while mean
target error rose to 6.09 and 6.55 mm. The shadow teacher labelled all 375
query boundaries without executing a plan.

Do not describe the 98.2% nominal result as fresh query-0 accuracy. On the 16
Stage 6.5 rollout starts, aggregate query-0 direction was 8/16, mean
teacher-target error was 7.09 mm, and 11/16 boundaries were materially
divergent. The new research program therefore treats recorded nominal states,
fresh query 0, and learner query 1+ as three separate cohorts.

## Final Stage 7 result

The final panel used 36 untouched paired scene cells and both locked training
seeds. All 72 rollouts were valid and paired reset hashes matched.

```text
seed 20260818: 26/36 hold-through-lift
seed 20260819: 27/36 hold-through-lift
mean:          53/72 = 73.61%
paired 95% interval: 62.50% to 84.72%
```

By radial band:

```text
aligned: 17/18
inner:   16/18
medium:  12/18
wide:     8/18
```

Mean, each-seed, and mean-lower-bound task gates passed. Training-seed
equivalence did not: the point difference was small, but its interval
(`-22.22` to `+13.89` points) did not fit inside the predeclared +/-10-point
margin.

The protected-contact acceptance gate also failed under the current profile:
57/72 rollouts recorded a forbidden contact and 63/72 had a counterfactual
protected stop. Monitor-only correctly requested zero actual safety stops and
recorded zero post-terminal queries. Contact calibration is still needed
before interpreting every trigger as damaging, but the predeclared protected
gate is not met.

All 72 rollouts contained strict executor-precision evidence, including many
successful task executions. Therefore that signal remains a separate
unresolved diagnostic, not a sufficient explanation for task failure.

## Current restrictions

- Preserve coherent e3 as the matched full-task baseline and coherent e4 as
  the stronger latest tested runtime for warm-start seed 20260818 40K.
  Select the horizon explicitly per experiment; no global default, checkpoint
  metadata, protected, or production promotion was made.
- Keep the original locked B2/O3 40K pair as the immutable lift-only
  initialization/control.
- Preserve coherent e2 as rollback and metadata-declared e1 as the matched
  contract control.
- Retain V6-F `015000` as operational fallback.
- Fresh-base near-contact pick-and-place Phases 0--6 and matched Phase 7 are
  complete.  Fresh-base seed instability was not resolved by more of the same
  training; the matched lift-first initialization historically produced 78/96
  and 74/96 strict-executor sealed full-task successes. Exact 96-identity
  truthful e3 reruns are 79/96 and 74/96, with corrected 2/96 and 6/96 raw
  executor-failure counts. The first seed's subsequent e4 result is 92/96
  strict (93/96 zero-extra-inset), with one terminal planner/executor failure.
  Preserve paired-repeat variance and distinguish executor/runtime changes
  from a change in learned weights.
- Use `pandavla_full_pick_place_panda_base_retreat_v2` for full-task verdicts.
  Preserve the v1-derived snapshot only as the documented scoring erratum;
  never reinterpret its zero-retreat values as physical evidence.
- Do not resume V6-H or broad recovery-mixture training.
- Do not mine recovery states from monitor-only runs.
- Do not select recovery states only at terminal failures or only when a
  disagreement threshold is crossed.
- If DAgger-style work resumes later, label every valid learner-visited query
  boundary and preserve complete phase and trajectory holdouts.
- Do not use nominal offline loss or row-0 error as the sole checkpoint
  selector.
- Preserve policy output, executor realization, physical contact, and task
  outcome as separate evidence layers.

## Evidence index

- [`v5_coherent_e4_original96.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_coherent_e4_original96.md)
- [`v5_coherent_e3_e4_confirmation.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_coherent_e3_e4_confirmation.md)
- [`v5_pending_open_runtime_control.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_pending_open_runtime_control.md)
- [`v5_current_query_event_control.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_current_query_event_control.md)
- [`experiment_trust_ladder.md`](/home/nir-sassy/SAIL/PandaSim/docs/experiment_trust_ladder.md)
- [`v5_generalization_program_final_handoff.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_generalization_program_final_handoff.md)
- [`v5_fresh_base_near_contact_pick_place_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_fresh_base_near_contact_pick_place_program.md)
- [`v5_b2_o3_e2_capability_expansion_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_b2_o3_e2_capability_expansion_program.md)
- [`v5_b2_o3_e2_research_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_b2_o3_e2_research_program.md)
- [`v5_closed_loop_generalization_research_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_closed_loop_generalization_research_program.md)
- [`v5_generalization_next_research_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_generalization_next_research_program.md)
- [`v5_practical_generalization_program.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_practical_generalization_program.md)
- [`v5_generalization_foundation_qualification.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_generalization_foundation_qualification.md)
- [`v5_planned_path_reviewer_remediation.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_planned_path_reviewer_remediation.md)
- [`v5_continuous_workspace_collection.md`](/home/nir-sassy/SAIL/PandaSim/docs/v5_continuous_workspace_collection.md)
- [`v6i_corrected_xy_grounding_pilot.md`](/home/nir-sassy/SAIL/PandaSim/docs/v6i_corrected_xy_grounding_pilot.md)
