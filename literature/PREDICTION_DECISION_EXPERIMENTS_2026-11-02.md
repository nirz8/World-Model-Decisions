# Experiments on prediction improvements and physical decisions

2 November 2026. **Start by separating missing predictive evidence from a scorer that cannot use that evidence.** A useful attribution or reproducible boundary can already justify further joint brainstorming. A later test can ask whether the diagnosis predicts the effect of a real model improvement under a different task or planner. This gives the user's fundamental question a concrete path without choosing its answer in advance.

The [source audit](CONSENSUS_CLAIM_AUDIT_2026-11-02.md) and [dedicated criticism](PREDICTION_DECISION_EXPERIMENT_CRITIC_2026-11-02.md) establish substantial prior overlap. The experiments below are a conditional program, not six simultaneous commitments or six novelty claims. Only small constructed CPU checks and existing-artifact inspection have run. GPU testing and policy training remain deferred.

## What counts as an improvement

Use success/failure or a declared physical utility as the main outcome. Pixel and latent error are supporting diagnostics. Define the prediction's current history, proposed action sequence, execution length, forecast horizon and subsequent controller. A prediction about completing an entire action sequence is not automatically a prediction about executing its prefix and then replanning.

For a fixed candidate set, distinguish three measurements:

- **Available opportunity:** how well the best candidate could do under the declared execution and continuation, compared with the fixed proposer or uniform selection.
- **Selection loss:** the utility forgone by the action actually chosen relative to that same-set reference. The reference is not a globally optimal action.
- **Control gain:** the paired change in completed-task success or utility after replacing a predictor or decision component in the full loop.

In stochastic conditions, estimate expected outcomes with independent repetitions. Selecting the best single lucky rollout overstates achievable opportunity. A realized binary outcome is not a success probability. If every available action's relevant outcome were known exactly and the selector maximized that same utility, a remaining failure would have to concern availability, execution, objective or information assumptions; aggregate predictive improvements do not supply that exact knowledge.

## Shared qualification before the experiment list

Freeze a modest manipulation family, actor/checkpoint, candidate sampler, observations, scorer, execution contract and success definition. Include the unchanged system, uniform candidate selection, a direct history-and-action outcome predictor, and a true-outcome reference. Reset and replay must be qualified before interpreting branches as identical-start comparisons. Use a declared evaluation distribution containing both routine and contact-sensitive decisions; do not retrospectively retain only failures or states where ranking helps.

Measure opportunity first. The earlier supplied-candidate JEPA/DINO panel is a positive control: both selected acceptable outcomes for all 36 goals. It provides no measured binary-success headroom or before/after improvement labels. Preserve it without changing goals to rescue a failure premise.

## Experiment 1 Separate prediction failure from scorer failure

**Question:** is information needed for a better choice absent from the imagined future, or present but overlooked by the evaluator?

**Design.** From each frozen start, generate one shared candidate bank and retain both the predicted future and the realized observation for each candidate at exactly the same execution horizon. Cross two evidence sources, predicted and realized, with the existing scorer and one stronger outcome evaluator. Fit this shared evaluator jointly on balanced real/generated development inputs; freeze it before comparing the two input types. Keep every paired state/candidate in one split, and count its shared outcome label once in the supervision budget. Domain-specific adaptation is a separate control, not the primary comparison. Freeze each arm's input whitelist, instruction/history/action access, sampled-future aggregation and continuation. Evaluate all four cells on the same held-out states. Also measure the direct history-and-action baseline with equal supervision and true physical utility.

**Interpretation.** A stronger scorer improving choices on unchanged predictions supports an extraction limitation. A remaining predicted/realized gap under matched scorers points to prediction/interface limitations. If even realized observations are insufficient for the declared outcome, investigate horizon, hidden state or scorer limitations before blaming the forecast. Failure of a finite probe does not prove information is absent. Domain shift between real and generated images can imitate prediction failure; cross-domain and balanced-domain scorer controls are essential.

**Existing work and residual.** Min already uses predicted versus encoded-realized endpoints. Yuan's WAM study explicitly lacks matched realized candidate images needed for this attribution. Useful physical evidence or a reproducible attribution can justify further work; surviving an actual model change would strengthen it. The oracle substitution itself is established.

**Decision gate.** If an ordinary evaluator or direct outcome predictor captures the available benefit, the next question concerns the value of imagined futures beyond that baseline. If neither predicted nor realized evidence supports the chosen utility, fix the experiment's information contract before expanding it.

**Effort.** First priority. Cached predictions and matched branch observations can support offline analysis without policy training. Collecting this bank requires a qualified simulator/WAM interface; those assets are not yet established here.

## Experiment 2 Locate the outcome errors that change the winner

**Question:** which reductions in success/failure prediction error change the best available choice?

**Design.** On the same candidate banks, compare outcome accuracy, Brier score, within-state success/failure discrimination, and errors among the highest-scored alternatives. Retain all states; report the fraction where within-state AUC is undefined because every candidate has the same label, and report mixed-state results separately. Vary nested candidate counts with a fixed sampling order. Use diagnostic oracle repairs that correct the same number or magnitude of errors in different parts of the score ordering, plus random repair controls. Keep candidate coverage visible. Then check whether the identified error property predicts outcomes for real before/after model checkpoints, rather than only constructed repairs.

**Interpretation.** Improvements in irrelevant or already dominated alternatives may leave decisions unchanged; a rare overestimated failure may dominate a large candidate pool. The question is whether this explains actual model improvements across fresh starts. Selection labels used to construct an oracle repair must never enter a deployable selector or held-out forecast.

**Existing work and residual.** Candidate-count sweeps, ranking metrics, center/response repair and optimizer exploitation are established. The useful extension is a verified relationship between a particular attainable outcome-prediction improvement and its choice consequences, including cases where the prediction metric improves and control does not. Merely finding one lower-error/worse-action example is insufficient.

**Decision gate.** If a simple conditional outcome/ranking metric explains the effect, retain that explanation. Do not add a complex score just because richer representations are available.

**Effort.** Second priority, reusing Experiment 1 data. No new policies. Offline oracle edits diagnose mechanisms; future learned validation remains necessary.

## Experiment 3 Test whether an improvement survives adaptive search

**Question:** does the planner change which errors matter after the world model improves?

**Design.** Use a genuine before/after predictor pair with the encoder, scorer and action interface held fixed where possible. Evaluate a common independent action bank, then log the union of candidates visited by each model's adaptive planner. Cross the model used during search with the one used for final selection. Freeze proposal seeds and budgets; report both equal model-query budgets and wall-clock cost where relevant. Compare best-individual execution with the planner's native output rule, such as an elite mean, in separate arms.

**Interpretation.** A positive fixed-bank effect that disappears on the planner's candidate distribution localizes a search interaction. Selection among strong supplied candidates, discovering candidates and executing an aggregate of candidates are different outcomes. Score the aggregate by actual execution rather than assigning it the elites' average outcome.

**Existing work and residual.** Wei already studies searcher/selector crosses and information schedules; Min includes native-planner follow-up. The extension must follow an attainable predictive improvement and prospectively predict its effect on the new search distribution. A crossover table alone is not new.

**Decision gate.** If the effect vanishes after matching candidate quality, output rule or budget, retain that ordinary explanation. Do not attribute it to a new world-model mechanism.

**Effort.** Conditional follow-up after Experiments 1–2. No policy learning; fresh planner/simulator evaluation would be required later.

## Experiment 4 Match the prediction to the actions actually executed

**Question:** is the improved forecast answering the same question that the controller needs answered?

**Design.** At identical starts and candidate actions, cross full-chunk execution versus prefix execution followed by a fixed continuation. Separately vary forecast horizon and target distance, keeping observation opportunities and computation explicit. Use predicted futures, corresponding realized futures and correctly matched continuation-outcome references. Change one factor at a time before testing interactions.

**Interpretation.** A forecast can become more accurate for a hypothetical full plan while becoming less useful for the controller's actual prefix-and-replan behavior. Alternatively, even exact short forecasts may not rank progress toward a distant goal. These explanations require different remedies.

**Existing work and residual.** Planning Limits already studies horizon, feedback, exact dynamics and subgoals. Yuan's full-chunk check changes the state panel too. This experiment isolates the contract/continuation effect and tests whether it explains a measured model-improvement effect. It does not revive the shelved feedback-dependent PPO/value-learning proposal.

**Decision gate.** If aligning the ordinary forecast/execution contract resolves the problem, record a confound rather than a novel algorithmic opportunity.

**Effort.** Primarily a required control when chunked policies are involved. PandaSim's documented action/execution traces are relevant, but its old studies remain closed.

## Experiment 5 Separate uncertainty from wrong dynamics

**Question:** when the available history allows several physical outcomes, which predictive improvement helps the stated utility?

**Design.** Predeclare hidden variations such as contact/friction state and repeat candidate actions under that distribution. Compare a point predictor, a distributional predictor and an ordinary calibrated outcome predictor with matched data and sampling budgets. Include a sufficient-observation control and an observation-matched belief reference; a privileged full-state reference is a separate ceiling. Hold outcomes fixed while comparing expected success and an explicitly chosen failure-sensitive utility.

**Interpretation.** Evaluate utility over the predicted outcome distribution, not utility of an averaged future. A model can predict a mean well while missing failure probability. Additional sensory information may be required; that is different from retaining or modeling the information already available.

**Existing work and residual.** Uncertainty-aware planning and belief-based control are established. A useful WAM result would show that this is the operative limitation in a defined manipulation setting and that a corresponding predictive improvement transfers, beyond those strong ordinary controls. Diverse generated videos do not establish calibrated uncertainty.

**Decision gate.** If a simple outcome model or legal-history belief baseline suffices, do not claim a new generative-WAM need. Do not infer unobserved outcomes from an oracle available only to evaluation.

**Effort.** Optional deeper branch. More repetitions and uncertainty accounting make it more expensive; no physical force/tactile assumption is required for simulation.

## Experiment 6 Predict the benefit before running the control evaluation

**Question:** can the proposed explanation predict whether a real model improvement helps, harms or leaves control practically unchanged on held-out tasks and planners?

**Design.** Use development tasks to freeze diagnostics and any mapping from them to a gain prediction. Freeze checkpoint-pair inclusion before observing downstream effects. Declare whether target-task calibration includes short transitions or terminal outcomes, and charge the same data budget to every baseline; no target-task success fitting of the gain predictor. Start with one holdout axis, such as a new task family, rather than requiring every axis in the first pilot. Later hold out planners and model families too. Keep dependent tasks, checkpoint siblings and candidate states together rather than splitting correlated episodes. Compare unchanged or same-budget continued-training controls with actual predictor improvements. Forecast gain before opening downstream outcomes, then measure paired completed-task outcomes on fresh starts.

Use aggregate outcome error, normalized reward/value error, ATM where applicable, within-state ranking diagnostics, and simple always-help/no-change forecasts as baselines. Freeze a practically meaningful effect threshold. Distinguish evidence of practical equivalence from an interval too wide to decide; allow unresolved forecasts and unresolved measured effects. Report magnitude/calibration and utility-weighted mistakes as well as signs. Independent task/checkpoint units, not thousands of correlated action pairs, determine generalization evidence.

**Existing work and residual.** ATM uses task-fit model-ranking calibration. Operator-on-F includes strong normalization alternatives. A separate author's help/hurt project already reports a failed prospective test. Therefore prospective diagnosis itself is not new. The target here is the effect of a specific learned improvement under a declared task/planner change, supported by the controlled evidence above.

**Decision gate.** If the explanation cannot beat simple baselines on held-out units, reject the proposed general factor. Retain narrower conditions only when they were declared before confirmation. A useful study must predict and explain a boundary, not relabel every exception after observing it.

**Effort.** Confirmation endpoint rather than the first experiment. Released before/after checkpoints may avoid training, but availability and equivalence require qualification. No training has been allocated.

## Cheap checks already executed

The standard-library [script](../diagnostics/prediction_decision_logic/checks.py) and [results](../diagnostics/prediction_decision_logic/results.json) contain exact constructions, not learned-world-model evidence:

| Check | Result | Design implication |
|---|---|---|
| Outcome prediction versus best choice | On 100 fixed actions, predictor A has 91% outcome accuracy, Brier 0.082, AUC 0.91 and a successful top choice. B has 99%, 0.019701 and 0.98 but selects a failure. | Even outcome metrics can improve while selection worsens. Inspect consequential comparisons. |
| Nested candidate count | In that construction, expected B success is 90.60% with four uniformly sampled candidates and 36% with 64, while oracle coverage rises. | Candidate expansion and scoring error interact. This is a constructed curve, not an empirical scaling law. |
| Monotone score transformation | Brier improves to 0.010145 with unchanged ranking and selected failure. | Changing score values while preserving their order cannot change a pure argmax choice. Brier improvement alone is not a calibration result; threshold/risk-aware consumers are a different case. |
| Continuation mismatch | Perfect full-plan forecasts choose the wrong action under the constructed different continuation; the matched-continuation oracle succeeds. | A true-future reference must match the actual decision target. |

The candidate-count formulas were checked by exhaustive enumeration of every subset in a smaller independent case, with zero discrepancy. The positive saved pusher artifact was read and hashed; no model inference or simulator rerun occurred. None of these constructions is a novelty claim or estimates how common a WAM failure is.

## Existing stack and practical order

Read-only PandaSim inspection confirms a documented ROS 2/Isaac pipeline, source-stamped observations, frozen-checkpoint evaluation, outcome monitoring, and four-row local TCP/yaw/gripper action contracts. Its persistent evaluator verifies scene geometry, but the documented matched runs are not bit-identical state or RGB restores. Arbitrary mid-episode branching for these experiments is not qualified. It contains VLA policies and evaluation infrastructure; a compatible action-conditioned WAM and matched predicted/realized branch bank are not established assets here. Existing robot results are simulation results; physical sensors and interfaces remain unqualified.

**Order:** qualify candidate/observation/execution evidence, run Experiment 1 with Experiment 2 on the same bank, then choose Experiment 3, 4 or 5 only if the diagnosis calls for it. Use Experiment 6 to test the eventual explanation. There is no fixed full-matrix allocation yet. The first protocol should state a practically meaningful effect and sample-size/precision target before collecting confirmatory data; small pilots should report intervals rather than call an unresolved effect absent.

The best immediate question is **whether a WAM improvement supplies new evidence that the decision procedure can use, and whether that evidence remains useful when the task or planner changes**. A broad statement that action conditioning, uncertainty or ranking matters is already established. A reproducible attribution or consequential boundary can justify further joint brainstorming. An eventual method claim would additionally need an attainable improvement and appropriate validation; that is not a prerequisite for retaining the problem now.
