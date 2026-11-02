# User novelty exemplars: QuantWAMs and Mem-World

Checked **2 November 2026**. These are the user's contribution exemplars, not our candidates. No model, simulator, robot, code or supplementary asset was run or downloaded. Only this new report was written. The parent owns Flash-WAM and the confirmed geometric MotionVLA comparison.

## Primary mechanisms and evidence

**QuantWAMs.** Its operative change is calibration for a multi-pathway, closed-loop WAM: pool outlier statistics only across coordinate-compatible contexts, retain cross-objective terms by forming saliency from the combined video–action gradient, and select precision-protected denoising steps through fixed low-precision interventions on restored FP16 rollout states. It builds on existing quantization primitives. Matched-budget comparisons include pooled versus independent masks, joint versus post-hoc saliency, and alternative schedules; the package preserves simulation success much better than generic PTQ controls. Reported efficiency concerns targeted blocks, not the full robot loop. Three-seed simulation estimates are positive; physical results are 17/30 versus FP16's 19/30 and matched-budget Atom's 12/30, supporting execution feasibility rather than equivalence. Calibration additionally needs labels, gradients and FP16 rollouts. [Primary v1, §§3–6](https://arxiv.org/html/2607.28405v1).

**Mem-World.** W-VMem changes what history conditions a future video: timestamped wrist-centered surfels associate observations with interaction stages; action-derived wrist poses query past frames using coverage, relevance, recency and redundancy suppression. Temporal layers are fine-tuned with retrieved context. Later memory updates use generated wrist views; initialization includes three cameras. Crucially, a retrieval ablation uses the same randomly-context-trained base for short-term, stride and W-VMem selection, supporting the retrieval mechanism rather than only extra tuning. Persistence and policy-evaluation results are positive. Synthetic-success post-training improves reported physical long-horizon success from 58% to 72%, with human selection and additional domain adaptation. Its relevance flag is not an object-identity posterior, and no general contact-fidelity guarantee follows. [Primary v3, §§3–5](https://arxiv.org/html/2606.18960v3).

**Reading ledger.** QuantWAMs: 2607.28405v1, 30 July 2026; main method, results, controlled ablations and limitations read. Referenced appendices A–E were not located in the available 13-page PDF/HTML. Mem-World: 2606.18960v3, 15 September 2026; main method, algorithm, results and limitations read. Supplementary results/protocols remain unread; proceedings equivalence unverified. No code, graphics or videos inspected.

## Calibration of our contribution threshold

These examples justify accepting a specific representation, calibration rule or training procedure built from established components. We should assess the **changed operation, its reason to help in a declared regime, and decisive controls**. A new primitive or theorem is unnecessary. Conversely, merely naming a WAM application of an identical baseline objective remains weak.

QuantWAMs illustrates a consequential resource–accuracy contribution, with decisions about where statistics can be shared and how deployment states enter calibration. Mem-World illustrates a consequential context-selection contribution using familiar geometry and memory tools. Neither should be dismissed because a sufficiently large network might learn comparable behavior implicitly.

More calibration data can reduce a finite-sample pooling advantage; it does not make incompatible coordinates interchangeable. Larger context and training budgets can strengthen ordinary retrieval controls, but must be compared at a declared cost and information budget. Scale is therefore a comparison axis, not a blanket dismissal. Stronger WAM-specific distillation or quantization can meet the user's bar when the operative change and resulting frontier are substantive.

## One adjacent construction A: association-marginalized memory denoising

**Status: exact procedure, unqualified advantage and novelty; not a selected method or allocated diagnostic.** The problem hypothesis is maintaining identity through occlusion while the object's configuration changes. It is not a source-established failure of Mem-World.

For a first bounded contract, use two objects and two possible global identity assignments \(P\). Memory contains immutable identity tokens and separately evolving state tokens. One assignment links identities to object slots across every view and physical future frame. All controls receive the same history \(h\), intervention action chunk \(A\), training identity labels and observations. Identity labels are training supervision, not hidden deployment inputs.

For \(Y_t=\alpha_tY+\sigma_t\epsilon\), use a shared conditional score model \(s_\theta(Y_t,h,A,P)\) and assignment classifier \(w_\phi(P\mid Y_t,h,A,t)\). Fit

\[
\mathcal L=\mathbb E\bigl\|s_\theta(Y_t,h,A,P,t)+\epsilon/\sigma_t\bigr\|^2
+\lambda\,\mathbb E[-\log w_\phi(P\mid Y_t,h,A,t)].
\]

Generate using \(\bar s=\sum_P w_\phi(P\mid Y_t,h,A,t)s_\theta(Y_t,h,A,P,t)\). At the correctly fitted population solution this is the ordinary marginal-mixture score identity. Dynamic state prediction changes configuration; the shared assignment binds identity across the predicted sequence.

**Decisive ordinary alternative.** Infer \(p(P\mid h,A)\), sample one global assignment, then generate from the same conditional WAM. Correct components give exactly the same marginal future law. A generic conditional latent-mixture WAM with the same labels, capacity and branch training is also mandatory. Noise-dependent responsibilities are needed for the marginalized score, not a capability missing from the hard-assignment sampler. Adding the same posterior-classification auxiliary loss to that control removes an easy supervision confound.

**What remains unresolved.** Marginalized generation might have different finite-fit error or sampling behavior, but this formulation supplies no directional prediction that survives the matched hard-assignment control. It can instead introduce posterior-classification error and branch cost. No new capability or finite-data advantage follows from correctness alone; the classical identity does not warrant a CPU test. Retain A as an open construction pending a concrete estimation rationale, rather than promote it or start another source sweep.

**Closure check.** This does not revive [ordered-operator revision memory](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/CRITIC_VLA_MEMORY_2026-11-01.md), [material-advected constitutive memory](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/MATERIAL_MEMORY_CRITIC_NOTES_2026-10-31.md), conditional-noise transport, or recency/counterfactual-history gating. It is also more specific than motion compensation. Nevertheless, those differences do not establish originality: the present operative learning rule maps directly to supervised conditional-mixture learning. A substantive further update has not been specified.

## Construction B adjudication: retrospective cache repair — 2 November 2026

**B as proposed.** Train conditional flow infilling of masked historical visual tokens given retained observations and executed actions. On a new real observation, clamp real entries and replace generated/missing cache entries in the preceding interaction interval. The suggested benefit was a coherent inferred effect history after a slip and later re-observation. A remains unchanged above.

**Operational-contract check.** The already-read Mem-World virtual-rollout contract provides generated wrist-frame writes after initialization, not new real endpoint observations ([§3.2, Algorithm 1](https://arxiv.org/html/2606.18960v3)). B therefore lacks its proposed real anchor there. A later generated frame could be used for joint resampling or consistency inference, but it is not new measured evidence of the achieved object effect; such an operation was not specified by B.

For the ordinary actual-execution baseline, a recorded image remains a real observation even when the object is occluded. If all retained real image tokens are clamped, there need be no interval to replace. Occluded object state is missing information **within** an observed scene, not an absent raw frame. Inferring it would require a distinct state/imputation representation and observation-consistency contract. Neither a missed-camera interval nor persistent imagined cache on the real-history path was established. Those assumptions must not be introduced to justify this construction retrospectively.

**Fair novelty comparison.** Conditional infilling and smoothing being established foundations is not itself a veto: the exemplars show that a useful, specific WAM operation built from familiar components can count. Here, however, B has neither a necessary repair target under the stated baseline nor an additional write/training operation distinguishing it from generic infilling with the same masks and targets. Its finite-data prediction consequently lacks a qualified deployment regime. This is an operational and contribution gap, not proof that learned memory repair cannot help.

**Disposition:** B is unqualified as formulated and merits no further construction/test allocation under this contract. No empirical model failure, exact whole-pipeline duplicate or score is claimed. No new source search, sensor-failure assumption, execution or other-file edit; assessment uses the primary reading recorded above.
