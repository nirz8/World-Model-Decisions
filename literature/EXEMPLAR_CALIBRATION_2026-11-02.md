# Contribution calibration from the user's examples

Checked 2 November 2026. The user named **FlashWAM, QuantWAM, MotionVLA and Mem-World** as examples of interesting work with the desired novelty level. They subsequently confirmed MotionVLA means **Injecting Geometric Motion into Vision-Language-Action Model,2606.08288**, not the humanoid paper. These are calibration targets, not our candidates. The goal remains active and unmet; GPU tests remain deferred.

## Flash-WAM

[Primary v2](https://arxiv.org/html/2606.05254v2), latest3October2026. Parent read main1–6, AppendixA and B through Table8 plus selected Table9 rows; text/equations/tables/captions, not graphics/code/logs/reproduction. No release audit. Metadata abstract and HTML body differ in reported step budgets/results; use body tables for qualified comparisons.

The specific change is modality-dependent consistency parameterization: action uses its clean-output estimate directly, while video retains LCM scaling. The analysis isolates quadratic versus linear low-noise gradient scaling. Matched-data/checkpoint/iteration comparisons include joint LCM, video-only distillation, action regularization and DMD2 variants. Regularization is competitive at two action steps but fails at one; a second WAM architecture supports transfer. The contribution is a diagnosed training incompatibility and focused repair. It reuses consistency distillation rather than inventing a new generative paradigm. Training uses four H100s; local feasibility is unqualified. The source's real-time claim is chunk-relative, not servo-rate control. Statistical uncertainty and independently optimized alternatives remain relevant limits.

## MotionVLA

[Primary v1](https://arxiv.org/html/2606.08288v1), only revision6June2026. Parent read main1–6 and AppendixA–C text, equations, tables and captions; no graphics, code, assets or reproduction audit.

A frozen TraceAnything encoder supplies past-only trajectory-field tokens. Current visual tokens query them; a history-action reconstruction loss shapes the retrieved representation during alignment, before fusion into pi0. The downstream stage removes that auxiliary head. Thus the method combines pretrained motion features, attention and an ordinary auxiliary regression objective into a control-specific interface. Alignment and component ablations, history-length controls and corruption tests support its mechanism; broader leaderboard rows are not all matched retrainings. Path efficiency conditions on successful episodes. Real-robot results are preliminary. Extra heterogeneous alignment data, extractor cost and training budget must count in a fair comparison. Longer histories do not consistently help in the reported sweep; that is not a general impossibility for larger history models.

## Mem-World

[Primary v3](https://arxiv.org/html/2606.18960v3), latest15September2026. Parent read main1–5, Algorithm1, equations, tables and captions. Supplement, code, graphics and reproduction uninspected; the separate critic will qualify additional access.

The completed, fully parent-read [independent audit](EXEMPLAR_CRITIC_2026-11-02.md) preserves the mechanism, matched retrieval control and downstream evidence. The contribution scale is a manipulation-specific retrieval/update design using established geometry, with demonstrated usefulness. Our next method may likewise use familiar foundations; it still needs an identifiable difference and consequential behavior.

## QuantWAMs

[Primary record](https://arxiv.org/abs/2607.28405), onlyv1,30July2026. The [dedicated method/control audit](EXEMPLAR_CRITIC_2026-11-02.md) is complete and fully parent-read. It qualifies the operative calibration changes, matched-budget comparisons and block-level efficiency scope. Referenced appendices were not located in the available PDF/HTML; no code or reproduction audit. Parent did not independently reread the full primary paper.

## What changes in our discovery process

Our interpretation of the user's examples: seek a concrete architectural, representational, training or inference choice that resolves a demonstrated mismatch in a competent VLA/WAM. Established primitives are allowed. A distinctive, useful combination can be a method contribution; new mathematics is not mandatory. Likewise an efficiency result can matter if a specific method makes an otherwise impractical model usable. This does not automatically establish novelty for a routine port or wrapper.

For a next construction, freeze one existing system and one suspected deficient operation. Specify the changed operation, expected finite-data behavior, same-information simple control, and an experiment that can reject the proposed explanation. Do not replace that baseline by an imaginary union of every possible stronger algorithm. More data/model capacity is a comparison to measure, not a universal veto. Conversely, do not claim a structural advantage when extra data or ordinary retraining could explain it.

The next bounded construction should stay near **usable motion history or persistent world-model memory**, with WAM training/compression as another eligible area. First compare actual operations to prior closures; a new memory label, recency gate, added camera, residual TD rule or ordinary distillation objective alone is not a proposal. The older ordered-revision-memory closure concerns replay-equivalent operator products, not all memory methods. No new candidate or experiment is claimed by this calibration note.

## Nearby comparison before construction

[RM-WAM2610.15305v2](https://arxiv.org/html/2610.15305v2), latest15October2026, checked2November. Parent read mainIII–V with equations, tables and captions, plus introduction/related-work passages; no appendix located in HTML. Graphics/code/assets/reproduction uninspected. The initially opened v1 is not the version used for this method comparison.

The model combines short visual memory with latent transition-event memory, injects them through gated adapters, and trains on modified-history conditions. Utility supervision assigns fixed targets1/.01 to reference/perturbed histories; these are reliability priors, not measured causal gains. Positive benchmark and physical results coexist with this interpretation. Main ablations remove memory branches, not a full suite isolating utility-label design. Action-to-video gradients stop in training; future video generation is omitted during policy inference. A generic gate, temporal-event representation or counterfactual-history augmentation is therefore an occupied operation, not our contribution.

**Construction status:** the parent question is whether useful historical object content can be reused while updating its physical state, instead of either copying a whole stale observation or rejecting it. No new algorithm is specified yet. Motion compensation, dynamic scene reconstruction and ordinary tracking are strong alternatives; the question alone does not qualify a method. The frozen comparison should retain the same historical observations, geometry/track estimates and training budget.

Additional **discovery-only** records: [Flow Equivariant World Models2601.01075](https://arxiv.org/abs/2601.01075), [OccSTeP2512.15621](https://arxiv.org/abs/2512.15621), [WAM-OPD2608.22364](https://arxiv.org/abs/2608.22364), and [Feedback World Model2605.15705](https://arxiv.org/abs/2605.15705). Search abstracts do not establish exact overlap, version currency or a remaining gap. No broad novelty claim, downloaded assets or execution.

## Community-interest evidence

The [official CoRL2026 workshop list](https://www.corl.org/program/workshops) includes both memory for robot foundation models and efficient embodied foundation models. The [memory workshop call](https://corl2026-memory.github.io/cfp.html) explicitly solicits spatial persistence, action-conditioned memory, revisit consistency and evaluations controlling for longer context. Both pages were read2November. This supports the relevance of the problem family; it neither establishes our novelty nor predicts acceptance. The call is already closed, so it is interest evidence rather than an available submission plan.

## First construction and next decision

The critic supplied [association-marginalized memory denoising, construction A](EXEMPLAR_CRITIC_2026-11-02.md#one-adjacent-construction-a-association-marginalized-memory-denoising). Its update is explicit, but its correctly fitted output distribution equals sampling one global identity assignment followed by the same conditional WAM. Noise-dependent mixture responsibilities alone therefore supply no capability advantage. This is not experimental rejection; a finite-data advantage has not been justified. No score, endorsement or CPU allocation.

The next construction must either supply a specific different estimation/training operation against that frozen same-information baseline, with a directional finite-data prediction, or leave A unqualified and move to a genuinely different mechanism. Do not run a toy mixture sampler merely to verify a known identity. Primary calibration and criticism are complete; another broad reading pass does not substitute for this construction work. All four user examples remain the contribution guide, including substantive WAM training/compression. The goal is active and unmet.


## Subsequent construction disposition

Memory A remains unqualified. [Memory B's retrospective-cache audit](EXEMPLAR_CRITIC_2026-11-02.md#construction-b-adjudication-retrospective-cache-repair--2-november-2026) found an observation-contract gap: virtual rollout has no new real anchor, while occluded real images are not missing frames eligible for rewriting. Generic conditional infilling supplies the stated update. No test or score; this does not reject memory research generally.

[Construction C1](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/EVENT_PHASE_CONSTRUCTION_2026-11-02.md) instead changes temporal attention to coordinates relative to a predicted contact event while preserving physical time. The critical control receives the same event and computed phase features with ordinary temporal attention. Current WorldSync evidence motivates action-following research, but does not establish C1's contact-timing premise. The completed [C1 critique](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/EVENT_PHASE_CRITIC_2026-11-02.md) admits a capped diagnostic but scores novelty/readiness4/10; no experiment has started. The user reports low remaining usage, so no further search or experiment is being initiated in this pass.


## Final bounded comparison before user-requested pause

[Feedback World Model2605.15705v2](https://arxiv.org/html/2605.15705v2), latest21October2026, checked2November. Parent read main§§3–4, opening§5, AppendixI excerpts and J–L; text/equations/tables/captions. Full experiments, remaining appendices, graphics, code and release uninspected. Metadata reports NeurIPS2026 acceptance; proceedings equivalence unverified.

The method carries an observation–prediction residual, adds a gain-scaled correction to candidate predictions, and weights guidance dimensions by action-induced variance. Fast-WAM-Joint uses an exponential moving average of observed video-latent errors. Positive comparisons include frozen-predictor filtering baselines and foundation-model prediction/control results. The convergence statement assumes bounded, convergent residuals and stable gain; empirical residuals continue varying. Thus generic online residual correction is already occupied. The inspected evidence does not establish a failure of a stronger action-dependent correction or provide our new algorithm.

**Disposition:** comparison saved, no new candidate or experiment. C1's optional learned diagnostic is not allocated now: its4/10 novelty/readiness remains below the requested direction bar. This is an allocation decision, not experimental falsification or a blanket rejection of phase representations. The user explicitly requested pause after saving. Resume from these dispositions only after a new user instruction; no background research is running.
