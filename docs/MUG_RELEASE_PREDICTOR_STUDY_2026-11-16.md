# Mug release predictor study and experiment contract

**Completed 16 November six-hour continuation:** [Study conclusion](MUG_RELEASE_STUDY_CONCLUSION_2026-11-16.md). Fresh independent replication gives6/8 for always-inward, current geometry, actual-future scoring and the bank ceiling. Pooled corrected16 origins leave only one extra completion over fixed inward, at226. Replication and learning gates fail. No predictor/perception/direct-outcome training ran; the84-branch learning comparison stays unrun. All125 owned jobs are terminal and used GPUs idle. The prospective methods below remain a design record, not an execution instruction. No more collection or automatic retries are allocated.

**Completed feasibility result:** [the audited servo cohort](../diagnostics/mug_release_servo_2026-11-16/README.md) gives5/8 here,5/8 lower,6/8 inward; the measured ceiling and both actual-future readouts also give6/8. A fixed correction exhausts this bank. Do not start learning on it to claim prediction benefit. The next step below is a fresh varied opportunity check; no model training or new-state collection has run.

The decision is **which short motion to execute immediately before opening the mug grasp**. Every candidate opens the hand on the same schedule and then uses the same robot-proprioceptive withdrawal policy. The research question is whether a verified improvement in forecasting the mug's motion changes that choice enough to improve native task completion, beyond simple geometry and a direct outcome predictor.

This is a staged falsification study. A local physical predictor is the proposed test instrument; no new training algorithm or improvement to Cosmos's video generator is claimed. The user permits experiments to refine this design. The two simulation cohorts below are the only execution allocated in this implementation; subsequent learning, new states and feedback experiments remain prospective.

## What was run to check the task

All eight saved384-command held-mug starts are development data: origins218–221 crossed with rim/handle grasps. The24 primary branches use release here, request15mm downward then release, or request30mm inward then release. There are two fixed technical replays per cohort, not independent observations. The first16 commands keep the grasp closed; the next16 open it in every arm. Requested Cartesian offsets are command definitions, not assumed achieved displacements.

The first cohort has a literal184-command shared tail. It finished0/24 native successes. The actual outward hand movement was much smaller than the nominal command sum, so it did not qualify this continuation for comparing release success. Preserve its physical outcomes; do not interpret them as evidence against predictions. The second cohort retains the same prefixes and release arrays and changes only the shared continuation to the previously working robot-pose servo:45mm upward, then340mm outward, with zero gripper commands preserving its open accumulator. Its online feedback uses robot proprioception rather than simulator mug state. Its fixed outward direction is inherited from the earlier privileged placement controller, so this is a controlled simulator experiment rather than a qualified camera-only system. The policy is identical across candidates; its numerical feedback commands need not be identical.

The second cohort's two calibration branches both completed natively. One also triggered the preregistered150mm target-error stop, because native first-success termination censored the remaining convergence. Preserve that failed gate/coordinator. A separately hashed amendment admits only the24 unrun slots: both measured motion checks already pass180mm outward and25mm upward, and neither calibration is repeated. Native utility, commands, candidates and weights are unchanged. Final results and independent audits are in the linked diagnostic reports.

Before interpreting a learning opportunity, require at least two native rescues over the best fixed plan across at least two originating seeds. Count all tied and failed states. A single fixed correction matching the outcome-informed ceiling fails this screen even if several candidates individually fail. Four origins cannot establish a general success rate.

## A predictor improvement that can actually be tested

**Input clarification for the pose-servo qualification:** a candidate is a feedback policy specified by its initial robot-pose target, opening schedule and pinned controller, rather than a predetermined32-command array. The predictor and direct baseline may receive that known policy specification and legal initial/history observations. They must never receive the recorded future32 commands, whose values depend on later observations and contacts. Predict the64-command state sequence conditional on the macro policy, including its416-anchored withdrawal. A direct multi-horizon recurrent head can learn that conditional sequence; a rolled dynamics head must compute feedback actions from predicted states. Actual future actions remain audit records/training targets only. This clarifies information access before any learner is fitted and changes no current physical branch or acceptance threshold.

Use **two copies of the same small object-motion predictor**, with shared, frozen visual perception. Both receive the current three native camera views, short visual/proprioceptive history, the known32-command feedback macro specification and the fixed continuation-policy definition. They predict mug and hand poses at matched future times, with64 commands as the initial study horizon. They never receive realized future servo commands: those depend on observations that do not exist at the decision time. Forecasting is conditional on the known continuation policy.

The common perception module estimates current mug/target pose from the legal images, in robot coordinates, and passes the same features/estimates to every learned comparator. Train and validate that module using training/validation simulator labels, then freeze it. A current-ground-truth-state version is a separate privileged diagnostic of perception limits, never the primary deployed selector. If the images cannot support the necessary current-state estimate, that is a failed prerequisite; do not launch another general-purpose visual-judge qualification loop.

A concrete initial dynamics head is a128-hidden-unit recurrent residual model, producing mug position, an upright-axis vector and robot pose at8-command intervals through64 commands. Inputs include the prescribed feedback macro and continuation policy, with causally available past actions/proprioception shared across comparators. Object poses/contact telemetry are training/evaluation labels only. Fixed-frame mug displacement error in millimetres and upright-axis angular error are physically comparable across both models; latent MSE from different encoders is not.

Train P0 on ordinary per-branch physical trajectory loss. Train P1 with the same architecture, initialization seeds, data, batches, update budget and trajectory loss **plus a same-start paired action-effect loss**: predicted differences between candidate mug trajectories should match their actual differences. Position errors use40mm as a fixed normalization; upright vectors use unit scale. Set the paired coefficient to1 before training, rather than tuning it against selected-plan success. Three paired training seeds measure learner variability; they are not additional task trials. This is ordinary supervised dynamics learning. Paired intervention supervision already appears in [WorldSync, version2, section3.4.3](https://arxiv.org/html/2608.24885v2); its use is an instrument for a controlled comparison, not our novelty claim.

**P1 is only a candidate improvement.** Select checkpoints on physics validation, never downstream test success. Proceed to the locked decision test only if P1 reduces both64-step mug-position error and pairwise action-effect error by at least20% on validation, the direction holds in at least three of four validation origins, and mean upright-axis error increases by no more than2 degrees. Report every metric and seed, including regressions. If this ordinary change fails, the predictor-upgrade hypothesis has failed this pilot; do not call more computation, nicer pictures or an oracle a better predictor. No automatic loss/model sweep follows.

## Fix the scorer before comparing the predictors

First test a transparent readout using actual future physical measurements on development cases. For candidate a, use the negative normalized mug-to-target distance at the matched forecast time:

`score(a) = -(horizontal distance / 40mm + absolute vertical distance / 100mm)`.

These dimensions and scales follow the unchanged native position tolerances. They are a ranking heuristic, not a new task utility or a probability of success. Candidate ties use the fixed order here, lower, inward. Tilt, machine/counter contact and stability remain separately reported quality diagnostics. They never relabel a native-positive outcome.

The actual-future readout is an analyst-only check: does this scorer applied to accurate futures recover native-success choices that the best fixed plan misses? If it does not, choose a different scientifically justified readout prospectively, or stop this task window; do not train a predictor to repair an unqualified scorer. Generated-image interpretation is unnecessary for this check. Use exactly the same readout for P0 and P1 physical forecasts. At deployment, the target position is the common frozen perception estimate; simulator target coordinates are used only in the separate actual-future diagnostic and training labels. An optional actual-current-state diagnostic separates perception from dynamics, with its privileged access stated explicitly.

The first planned horizon is64 commands: opening ends at32 and the shared lift completes at64. All matched endpoints must exist before interpreting their forecast error. If native termination censors an endpoint, retain the outcome and report missing endpoint coverage; do not freeze or extrapolate the last frame as an actual future. Validate horizon/readout feasibility on development data before locking new test states. The pilot is not permission to silently change32-step Cosmos forecasts into64-step forecasts.

## The minimum fair learning comparison

The next allocation, if the current screen fails, is only an eight-new-origin opportunity block (24 candidate branches), not the full learning study. Freeze the placement-error/approach assignments and pose-servo candidate targets before that block. Use held-phase targets here,15mm lower or30mm inward, all reached by the same robot-pose servo with fixed16-command budget/cap; measure attainment rather than calling a command sum a displacement. Include modest, predeclared pose and motion variation around ordinary carry trajectories; do not choose offsets from desired success labels. If one fixed plan or the frozen current-state geometry rule matches the measured ceiling, stop this release formulation rather than grow a training bank. This qualification block remains development data and outside the locked test.

After the opportunity and readout checks pass, use16 new training origins, four validation origins and eight locked test origins, each with three release candidates: **84 physical branches**, plus prefix construction and explicit technical controls. This is a large-effect pilot, not a powered final paper experiment. Existing eight starts remain development-only and cannot become the held-out test. Every sibling grasp, perturbation, candidate, history frame and future from one originating episode belongs to one split.

The held-mug decision distribution must be specified before collection. Include predeclared small lateral and height placement errors and both grasp approaches, assigned by seed rather than outcome. Record actual attained offsets and prefix failures. Do not retain only states with mixed candidate success, replace easy cases, or add progressively harder cases until the result is favorable. If a new balanced opportunity block again admits a universal fixed correction, stop the learning allocation.

At the same eight test starts compare these choices against the *same24 measured branch outcomes*:

| Comparator | What it establishes |
| --- | --- |
| Release here, and each other fixed plan | Whether one universal correction suffices |
| Best fixed plan chosen on training origins | A fair fixed-plan competitor, without test-label selection |
| Uniform random candidate, analytically averaged | Candidate quality without a predictive selector |
| Current-state geometry rule | Whether visual mug/target alignment alone solves the choice |
| Direct history-and-action native-outcome predictor | Whether predicting the physical future adds value beyond directly predicting completion |
| P0 plus fixed physical readout | Baseline forecast-based choice |
| P1 plus the identical readout | The predictor-only intervention |
| Actual future plus identical readout | Analyst-only readout limit |
| Best measured branch in each state | Outcome-informed finite-bank ceiling, never a deployable method |

The geometry rule and direct predictor receive the same frozen perception features, legal history and candidate actions as P0/P1. Freeze the geometry rule on development/training data, including abstention/tie behavior. Let the direct predictor use the same training episodes and all available simulator supervision as auxiliary targets, with its final output trained to native completion; this avoids handicapping it by withholding labels that the dynamics model receives. Match parameter/update budgets and report perception, collection and inference costs. The direct comparator's sampler may use the same paired batches. No future labels, source outcome flags, origin IDs or simulator object state enter deployable inputs.

The direct baseline matters especially because [Gao and colleagues, version1, section5.4](https://arxiv.org/html/2610.37196v1) report that a current-state/action ranker comes close to an imagination ranker within training tasks. More accurate forecasts alone are insufficient evidence of a useful contribution.

Seal all test predictions, scores and selected candidates before revealing test outcomes. A custodied outcome key stays outside model inputs. All methods reuse the same outcomes; there is no new simulator trial per model seed or baseline. Repeat the same full physical state only to qualify reproducibility. Exact deterministic repeats do not establish variation across reset errors or hidden physics.

## What would validate or reject the direction

Report separately: held-out absolute mug-position error, relative action-effect error, tilt error, selected native completions, rescues, harms and regret to the measured ceiling. Report results by origin and preserve all ties. Eight test starts have coarse resolution: two additional completions are25 percentage points. Treat that as a continuation signal if spread over independent origins, not a precise population estimate or statistical proof. No benefit with a broad interval is unresolved, not practical equivalence.

The important possible conclusions are distinct:

1. No choice headroom: these candidates/states cannot test prediction value.
2. Accurate futures fail with the fixed readout: the scorer or horizon is the bottleneck.
3. P1 fails the forecast gate: no verified predictor improvement was obtained.
4. P1 predicts better but chooses no better: the measured predictive improvement does not transfer under this planner.
5. P1 improves native choices but geometry/direct prediction matches it: useful correction, but no demonstrated need for explicit futures.
6. P1 improves forecasts and choices beyond the simple competitors: a promising single-decision result; next test the feedback boundary and additional contact regimes.

Only after conclusion6, or a well-resolved mechanistic variant of4, add a matched feedback experiment. At the same decision state compare committing the full32-command release with observing again after the16 held commands and choosing the remaining release suffix from a predeclared set. Train/evaluate those suffixes explicitly; a16-command suffix cannot silently reuse a32-command action contract. Hold remaining task budget and continuation policy fixed. Include the geometry and direct-outcome methods in both feedback conditions. Cache identical selected paths and count their outcomes once. The question is whether better prediction matters most before an action that observation arrives too late to undo, and whether frequent feedback removes that benefit. Existing [Planning Limits, sections6 and7](https://arxiv.org/html/2609.39235) already study feedback/replanning and world-model-guided VLA choice, so a factorial table alone is not a novelty claim.

## Research contribution and strongest objections

The intended addition is a controlled, physically measured account of *which improvement in predicting release/contact effects transfers to action choice, and how the opportunity changes with observation timing*. The first mug study is a feasibility test of that account, not yet a six-month research contribution. The imported [dedicated design critique](../literature/PREDICTION_DECISION_EXPERIMENT_CRITIC_2026-11-02.md) applies: fix information access, pair labels/splits, distinguish oracle substitution from a learned upgrade, and retain direct outcome and ordinary scoring baselines.

The strongest objections are that geometry may already solve these local corrections; paired-effect training is established; a small supervised model differs from Cosmos's generator; the current bank has only four origins; and a single deterministic continuation does not establish calibrated risk. If simpler approaches match P1, do not present the work as evidence that explicit imagination is necessary. A broader result requires fresh contact conditions or tasks and prospective predictions of where the improvement helps, rather than a larger retrospective example bank.

Source reading for this design: WorldSync v2 main3.3/3.4, especially3.4.3; Gao v1 main5.4/discussion; Planning Limits HTML contents and main context plus AppendixA relation to other model families. Text/equations/tables only, not a reproduction or full supplement/code audit. Prior imported readings are separately recorded. The numerical gates and model architecture above are our prospective choices, not thresholds supplied by those papers.
