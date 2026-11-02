# Evidence behind the prediction to decision question

Checked 2 November 2026. The user supplied a Consensus synthesis in the attached `Pasted text.txt`. Its references are useful leads, but its conclusion that action-conditioned structure determines transfer is stronger than the inspected evidence. The useful research target is a conditional explanation of which attainable model improvements change physical decisions. The [experiment plan](PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md) distinguishes established controls from possible contributions.

## Corrections that change the experiment design

| Synthesis claim | Qualified reading | Consequence |
|---|---|---|
| Action identifiability produces 98.8% pairwise accuracy | [ATM](https://arxiv.org/html/2606.09028v2) reports **model/checkpoint ranking**, with pairs separated by more than five success points. Its coefficient is fitted within the task. It is not 98.8% correct action choices. | Include ATM as a model diagnostic, not an action-selection oracle or a general guarantee. |
| Action-conditioned structure is the decisive answer | ATM acknowledges irreducible inverse ambiguity; [Wei](https://arxiv.org/html/2609.33030v1) makes the required distinctions depend on query, candidates and planner. | Action recovery, outcome accuracy and useful action choice are different properties. |
| Correcting action responses is preferable to reducing the large common error | [Min](https://arxiv.org/html/2610.05550v1) finds this in only part of its comparisons; other executed-action tests favor center repair. | Do not select response error as the universal critical factor. |
| Five-step world models fail beyond five steps | [Planning Limits](https://arxiv.org/html/2609.39235v1) keeps rollout length fixed while moving the target farther away; its exact-dynamics control also changes scoring representation relative to learned models. | Test forecast quality separately from target distance, scoring and rollout budget. |
| WAM selection improves a VLA from 65% to 77% | The same study uses demonstration-derived subgoals; the adapted VLA has simulator-state inputs. | A useful positive result, with privileged information to match in comparisons. |
| Physical priors ensure admissible contacts and forces | Those cited sources were not method-qualified in this bounded pass. | Do not use this asserted guarantee to choose a method or interpretation. |

The position paper [Yu et al.](https://arxiv.org/abs/2606.15032v2) is an evaluation argument/synthesis, not an intervention proving a unique cause. The attached drift, distractor and simulation-distillation percentages were not requalified here and are not used as experimental premises. Previously qualified Feedback World Model evidence remains in the exemplar note. None of the attached numbers should be pooled across distinct tasks, metrics or information access.

## The closest new evidence

[Beyond Visual Quality](https://arxiv.org/html/2609.24745v1) already measures same-state action alternatives under a fixed continuation, ranking, candidate counts and complete-chunk execution. Its crucial remaining attribution problem is whether useful evidence is missing from predicted futures or missed by the scorer. Matching realized candidate images were unavailable for this comparison. The full-chunk panel changes states and execution length together, so it does not isolate execution length. This motivates a controlled WAM extension; Min's predicted/realized endpoint comparison means the substitution principle itself is established.

The [dedicated critique](PREDICTION_DECISION_EXPERIMENT_CRITIC_2026-11-02.md) qualifies Min and Wei's strong prior controls. Wei already crosses searcher and selector, varies information timing and changes queries. A new factorial table or an aggregate-error/control scatterplot would add little without a consequential residual and independent confirmation.

Older [objective mismatch](https://proceedings.mlr.press/v120/lambert20a.html) and [value equivalence](https://papers.neurips.cc/paper_files/paper/2020/file/3bb585ea00014b0e3ebe4c6dd165a358-Paper.pdf) already challenge global prediction accuracy as the control objective. Probabilistic planning is also established, for example [PETS](https://arxiv.org/abs/1805.12114v2). These are mandatory conceptual alternatives, not a reason to abandon current WAM questions.

## Prospective forecasting is also occupied in part

[Operator-on-F](https://arxiv.org/abs/2607.04464v2) studies diagnostic error against control return. The critic finds that ordinary normalized reward/value errors also recover its principal ordering, making normalization an essential control. Its inspected study does not establish prediction of actual model-improvement effects across held-out task/planner pairs.

A **separate** [Dingli Su project page](https://suuttt.github.io/projects/2026-07-16-world-model-help-or-hurt-cross-model/) reports that a prospective help/hurt diagnostic failed on ten held-out tasks. This is an author's unvalidated report, not a correction to Donna Vakalis's Operator-on-F paper. It prevents claiming that prospective help/hurt has never been attempted. The residual sought here concerns a specific learned improvement and its downstream gain, rather than only whether a world model should be used at all.

## Reading and access ledger

All dates below are version dates checked 2 November 2026. HTML text/equations/tables and PDF text were used; no figure-image, raw-run reproduction or publication-version-equivalence audit is implied.

| Source | Version | Qualified depth and access |
|---|---|---|
| Min 2610.05550 | v1, 4 October 2026 | Critic main §§3–8, B/C, F.3, selected F/G and I controls; parent read critic in full. |
| Wei 2609.33030 | v1, 26 September 2026 | Critic main §§3–6, D/F/H, selected C/E/G; parent read critic in full. |
| ATM 2606.09028 | v2, 30 September 2026 | Parent main §§1–6, selected result tables/reproducibility text. New full methods reading; no appendix/code audit. Text says code to be released upon acceptance. |
| Planning Limits 2609.39235 | v1, 30 September 2026 | Parent abstract, selected main results/conclusion, setup and Appendices L/N, selected K/M/O/P. Not a full methods/appendix read. No release audit. |
| Beyond Visual Quality 2609.24745 | v1, 21 September 2026 | Parent main I–VIII including III–VII methods/results and limits. Appendices not fully read. No release/raw-candidate access established. |
| Operator-on-F 2607.04464 | v2, 15 July 2026 | Critic main and Appendices A–D; separate author-blog correction inspected. Exact provenance in critic addendum. |
| JEPA-WMs 2512.24497 | v4, 2 September 2026 | Metadata refreshed; reused prior qualified paper/code audit and positive local artifact. No new inference. |
| Yu 2606.15032 | v2, 28 June 2026 | Metadata and abstract only; discovery/context, not mechanism evidence. |
| Lambert et al. 2020 | L4DC proceedings | Official landing-page abstract read. PDF fetch rejected for size; no fresh full-paper claim. |
| Grimm et al. 2020 | NeurIPS proceedings | PDF text through background, value-equivalence definition and opening properties; not full proofs/experiments. |
| PETS 1805.12114 | v2, 2 November 2018 | Metadata and abstract only; baseline family qualification still needed before implementation. |
| Smart Predict then Optimize 1710.08005 | v5, 19 November 2020 | Metadata only in this pass; not used for technical claims. |

The broader uncertainty/objective-mismatch surveys and search-result explanations were discovery aids. The plan does not inherit their technical claims without the primary qualifications above. Asset readiness is separate from paper access; current compute and uninspected checkpoints remain unqualified.
