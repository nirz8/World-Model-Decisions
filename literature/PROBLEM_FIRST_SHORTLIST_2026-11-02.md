# Problems worth joint solution brainstorming

## Subsequent user refinement — supersedes the first question below

The user promoted **“What makes an improvement in world-model prediction translate into better physical decisions—and when does that transfer break down?”** This is broader than asking whether consequences are predicted accurately enough in unfamiliar situations: it leaves open which prediction properties matter and how a decision procedure uses them. Accuracy and distribution shift are possible factors, not presupposed explanations. This is the active discussion subject, with the other two problems retained as alternatives. The comparison and dedicated critique below preserve the earlier narrower scope; they are not a new literature/novelty audit of the broader framing. No new experiment or method.

Checked 2 November 2026. The user resumed discovery with a new criterion: a consequential open problem can be worth pursuing before we have its method. This report ranks discussion priorities, not algorithm novelty or publication probability. The [dedicated critique](PROBLEM_FIRST_CRITIC_2026-11-02.md) is complete and fully parent-read. No project or method is selected; no experiment was run in this pass.

## Recommendation

**Start with action-conditioned world models that support reliable action choices in unfamiliar interactions.** Memory through occlusion is the strongest alternative; transferable learning from ambiguous video is third. This ranking combines direct evidence of a consequential residual, fit to the user's interests, and a bounded simulation-first path. It is our judgment, not a measured score.

| Priority | Plain-language problem | Why it deserves attention | Main uncertainty |
|---|---|---|---|
| 1 | Can the robot trust its imagined consequences when choosing what to do? | Prediction improvements do not reliably establish better decisions or transfer. | How much remains after ordinary, well-covered interaction data? |
| 2 | Can it remember the right object while updating what happened to it? | Later manipulation depends on identity, physical change and incomplete observations. | Does competent history/tracking already suffice at practical cost? |
| 3 | Can it learn useful robot behavior from video without knowing the commands? | Large video collections could supply transferable experience. | Does a small amount of ordinary command grounding capture most of the benefit? |

## 1. Action consequences that remain useful for decisions

**Example.** Two feasible grasps look almost identical. One holds the cup; the other slips. A useful world model must distinguish their consequences well enough to prefer the better action in a new situation. Producing plausible arm motion is insufficient.

**What is already established.** [WorldEcho/WorldSync](https://arxiv.org/html/2608.24885v2) reports off-expert action-following weaknesses, improvement from broader action coverage across six baselines, further training gains, and positive downstream policy results. Its aligned end-effector trajectory metric does not directly establish correct object-contact outcomes. [CureWM](https://arxiv.org/html/2610.09134v1) improves failure discrimination using execution-verified counterfactual data. It also reports uneven transfer, a repair–control trade-off, and no statistically established best-of-N control improvement at its evaluated scale (§6.4, Appendix E). These are partial successes with concrete limitations, not evidence that all WAMs fail.

**Precise open question.** After competent data-based repair, how reliably can a model rank feasible candidate actions by their physical consequences on held-out interactions? Does the remaining error change actual choices and task outcomes? Prediction metrics, candidate ranking and closed-loop control are distinct endpoints.

**Our inference, not yet measured.** A practically important gap may remain at unfamiliar success/failure boundaries. Its prevalence, cause and tractability are unqualified. A future-work statement alone does not establish that a new algorithm is necessary.

**Strongest objection / scaling.** The missing ingredient may mainly be representative successes and failures. More diverse data already helps; larger models may help too. Ordinary conditional dynamics, failure-data training and simple state-based simulation are serious alternatives wherever they receive comparable information. Do not make an architecture-defect or scale-immunity claim.

**Scope and feasibility.** A bounded manipulation family, executable action alternatives and held-out object/interaction combinations can isolate consequential mistakes. Separate changes to the predictor from changes to the candidate-generating policy. Compare decision errors and success, not only video similarity. This fits simulation first; later Panda validation need not depend on force sensing. Model/checkpoint access and compute remain unqualified, so six-month feasibility is plausible rather than established.

**What would lower its priority.** Representative candidate choices already work reliably, or matched ordinary interaction coverage removes consequential errors at acceptable cost. Preserve the earlier **36/36 positive supplied-candidate pusher result for both JEPA and DINO**; do not select harder cases simply to rescue that failed premise. This recommendation does not revive event-phase C1 or any rejected method.

## 2. Memory that preserves identity while updating physical state

**Example.** The robot sees which cup contains an item, moves it behind an obstruction, and later must act on the correct cup. It must retain what was observed, update what its actions changed, and distinguish that knowledge from an unseen outcome.

**Existing progress.** [Mem-World](https://arxiv.org/html/2606.18960v3) provides positive action-facing memory evidence, including a matched retrieval comparison; [geometric MotionVLA](https://arxiv.org/html/2606.08288v1) supplies positive motion/history controls. Earlier qualified SimpleARM, RM-WAM and CogMemory readings add strong alternatives. [OPIS](https://arxiv.org/html/2609.35052v2) measures object-preservation weaknesses in video generation, but does not test robot decisions or identify a failed internal memory mechanism.

**Precise open question.** Under practical history budgets, can a system preserve action-relevant object identity while revising configuration and uncertainty after interaction and occlusion? The consequence must be a later physical decision, not merely a better reconstruction of past images.

**Unresolved inference.** Existing readings motivate this slice but do not establish a broad failure of competent full-history policies. Actual robot history and a virtual WAM rollout have different evidence: the latter does not acquire a new real observation by generating another frame. Unobserved slips cannot become known through memory alone.

**Strongest objection / scaling.** Longer context, recurrence, geometry and ordinary tracking may be sufficient. That does not automatically eliminate a practical memory–accuracy problem, but it prevents claiming a fundamentally missing capability without comparison.

**Scope / demotion.** Controlled occlusion with separately varied identity and physical changes is simulation-friendly and potentially Panda-compatible with RGB/proprioception. First establish a decision-relevant residual against practical full-history/tracking controls. Lower priority if those controls suffice, or if the difficulty actually requires a sensor we lack. This is the best alternative if the user prefers memory/representation over model-based decisions.

## 3. Useful action knowledge from ambiguous unlabeled video

**Example.** A stationary drawer could mean “no command,” “pulling against a latch,” or “pushing the wrong way.” Similar visible effects need not correspond to the same command, especially on another robot.

**Existing progress.** [LAOM](https://arxiv.org/html/2502.00379v5) empirically demonstrates nuisance-retention problems and benefits from sparse action supervision in its tested setting. CLAM, GLAM, SkeLAM and UMI-Bridge supply positive command/motion grounding alternatives; their exact qualified scope is in the [latent-action audit](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/CRITIC_LATENT_ACTION_2026-11-01.md).

**Precise open question.** With a realistic small grounding budget, how much can ambiguous action-free video improve transferable control beyond ordinary visual pretraining and labeled play? Downstream transfer and label efficiency matter more than recovering a unique latent command.

**Strongest objection / scaling.** Command nonidentifiability is a real information limit, not evidence that useful learning is impossible or a new algorithm is needed. More data, history, kinematic cues and sparse labels may recover all the practically useful information. Existing positive results must remain in the comparison.

**Scope / demotion.** Narrow source–target transfer is plausible within six months; broad internet-video pretraining is not qualified. Match robot labels, video amounts and teacher access. Lower priority if ordinary sparse grounding captures the useful transfer, or benefits arise from extra labels rather than unlabeled video. This has high scientific appeal but more data/interface risk than the first two.

## Why the other two are not first

Task × constraint composition remains interesting and Panda-friendly. Our inspected evidence less clearly isolates a residual beyond balanced instruction data, full-instruction policies and established skill/constraint planning. Physical failure diagnosis also matters, but is narrower when ordinary adaptive recovery suffices; distinguishable causes and available sensing must be specified. Neither is rejected because we lack a method. See the [critic](PROBLEM_FIRST_CRITIC_2026-11-02.md) for strong prior alternatives and demotion criteria.

## Reading and access ledger

Checked 2 November 2026. Depth refers to readable source text/equations/tables; no graphic inspection, model reproduction or publication-version equivalence audit is implied.

| Source | Version / latest date checked | Reading and limits |
|---|---|---|
| CureWM, 2610.09134 | v1, 6 October 2026 | Earlier qualified main §§2–7 and selected B/D; refreshed §6.4 and selected D.4–G.2 text this pass. Official repository README and LIBERO backend read; directory listings inspected. README excludes redistributed checkpoints/datasets. Backend contact flag uses a command/delay heuristic, not measured contact. No installation or execution; upstream assets unqualified. |
| WorldEcho/WorldSync, 2608.24885 | v2, 23 October 2026 | Earlier same-day main §§3–5, selected C/D/E; reused, not reread in full. Exact scope in [C1 source qualification](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/EVENT_PHASE_CONSTRUCTION_2026-11-02.md#qualified-motivation-and-its-limit). |
| MiraBench, 2605.29360 | v1, 28 May 2026 | New selected §§3–5.1, scattered later text and limitations; a longer output was truncated. Mixes numeric-action and language interfaces; expected failures are not uniformly execution-verified. Pilot optimism reporting appears inconsistent between table/body/appendix; no absolute rate used. Supporting context only, not central evidence. |
| OPIS, 2609.35052 | v2, 20 October 2026 | New aggregation, main evaluation/results/limitations and selected appendices. Short video-preservation evaluation, not policy-memory test. Strict composite score is not success probability; object-count trend is not a controlled causal result. Code/data links seen but releases not audited. |
| LAOM, 2502.00379 | v5, 12 June 2025 | Metadata refreshed; prior critic §§4–5,7 reading reused. Distracting-control evidence is not a universal video-transfer impossibility theorem. |
| Mem-World / geometric MotionVLA | v3, 15 September / v1, 6 June 2026 | Reused [exemplar calibration](EXEMPLAR_CALIBRATION_2026-11-02.md) and completed critic, without a new full reading/version check. |

Primary links: [CureWM repository](https://github.com/jiuyixu25/CureWM), [MiraBench](https://arxiv.org/html/2605.29360v1), [OPIS repository](https://github.com/SSStarain/OPIS). CureWM LIBERO backend blob SHA inspected: `8ec20d6b74ef3834c6b156d26c93425bf7a86588`. A read-only `hf papers info` attempt failed with DNS resolution; primary web/connector reads supplied the evidence instead. No credentials, downloads, environment changes, GPU or robot work.

## Next collaborative step

Use problem 1 as the first brainstorming subject: agree which wrong physical prediction would actually change the robot's decision, and which generalization matters. Keep memory as the substantive alternative. We have enough evidence to discuss problems; we do not yet have a new method, a qualified pilot or a six-month commitment.
