# Problem-first discussion priorities

**2 November 2026.** The user has resumed research and changed the strategy: identify interesting unresolved problems for joint brainstorming. This supersedes the pause and method-admission language in older handoffs. **An absent algorithm is not a rejection reason.** Rankings below concern discussion priority, not method novelty or publication probability. Existing method rejections remain recorded without disqualifying their underlying problems. No new source search, model, experiment, download or source-project change.

## 1. Action-faithful WAM prediction beyond expert actions

**Exact slice:** predict decision-relevant object consequences of feasible deviations from demonstrated actions, including ineffective contacts and failures. Separate appropriate arm motion from correct object response, and prediction quality from actual candidate ranking. Arbitrarily unsupported extrapolation is too broad a target.

**Evidence:** the qualified WorldSync/WorldEcho comparison finds gains from broader action data across all six baselines, with additional same-backbone training gains. Its DTW-aligned end-effector metric does not establish contact-timing accuracy. CureWM reports useful failure-data repair but uneven prediction-to-control transfer. FACT and HF-WM provide positive failure-modeling and policy-evaluation alternatives. These establish importance and partial solutions, not universal action blindness. Our released JEPA/DINO contact comparison remains **positive: 36/36 selected goals for both models** under its supplied-candidate protocol.

**Unresolved inference:** which consequential off-expert errors remain after representative interaction coverage and ordinary conditional-model training? Distribution shift is credible; an intrinsically deficient WAM architecture is unproved.

**Importance/scale:** high relevance to using WAMs as evaluators. Data coverage is a leading explanation, not a nuisance to exclude. More capacity may help; missing observations/support cannot be treated as free information.

**Six months/Panda:** relatively favorable for a narrow visual pushing or grasp-interaction class; no force sensor required. **Demote if** representative, predeclared candidate choices are already reliable, or ordinary matched interaction data removes the practically important errors at acceptable cost. Do not hunt selectively for failures after the successful local test.

## 2. Action-relevant memory when objects change and become occluded

**Exact slice:** retain identity and useful appearance while updating configuration after interaction; preserve uncertainty when the achieved effect is unseen. Evaluate a later action that depends on this distinction, rather than historical-image reconstruction alone.

**Evidence:** Mem-World's matched retrieval control and long-horizon physical-policy improvement support the value of structured history. MotionVLA's motion/history controls likewise establish useful action-facing information. SimpleARM already handles uncertain/reacquired records; RM-WAM and CogMemory provide learned alternatives. These are positive solutions. Their inspected evaluations do not establish that identity/state separation is generally solved—or that a competent full-history model necessarily fails.

**Important contract:** real policy histories contain actual, possibly object-occluded frames. Virtual WAM rollouts receive generated futures without new real endpoint evidence. Memory B's missing-anchor rejection does not reject either memory problem; it prevents conflating them. No method can know an unobserved slip merely because memory persists.

**Importance/scale:** high for persistent manipulation. More context, better tracking and larger recurrent models are serious explanations/controls. A practical accuracy–memory–compute trade-off remains interesting even if unlimited context could resolve it.

**Six months/Panda:** favorable with RGB/proprioception and controlled occlusion/state changes. **Demote if** ordinary full-history or geometry/tracking memory handles the decision reliably at practical cost, or the proposed task requires unavailable sensing rather than retaining existing evidence.

## 3. Useful robot-transferable actions from ambiguous unlabeled video

**Exact slice:** benefit from action-free transitions without falsely treating visible change as a unique robot command, especially at blocked contact or across embodiments. The target is downstream transfer and label efficiency, not universal command recovery.

**Evidence:** the qualified LAOM study shows nuisance retention and benefits from grounding; CLAM, GLAM, SkeLAM and UMI-Bridge already offer positive command/motion anchors. Our analytical blocked-transition example shows that different commands can yield the same visual transition. AC-LAM's additive identities alone do not identify commands. These are information/interpretation boundaries, not measured failures of every latent-action learner.

**Unresolved inference:** how much ambiguous video can contribute to transferable control, with a realistic small grounding budget, beyond ordinary pretrained features and labeled play? This remains worthwhile without a proposed remedy.

**Importance/scale:** high potential leverage from human/video data. More identical ambiguous examples cannot reveal a hidden command, but scale and sparse grounding can still improve useful control; nonidentifiability does not prove a new algorithm's advantage.

**Six months/Panda:** medium feasibility; narrow source–target transfer is plausible, internet-scale training is not qualified. **Demote if** ordinary sparse command grounding consistently captures the useful transfer, or gains depend on extra labels/teacher access rather than unlabeled observations.

## Other two discussion problems

**Systematic task × constraint instruction composition:** important and comparatively Panda-friendly, particularly when a constraint changes an early grasp/path rather than just an entity name. CRAFT's fixed-operation/entity-edit scope is a boundary, not an observed failure outside it; ProgramPort and temporal-logic/skill-planning work preserve strong positive alternatives. Current evidence is weaker for prioritizing this over the three above. Balanced composition data, full-instruction policies and ordinary constraint-aware planning may explain much of the difficulty. **Demote if** those controls generalize at practical budgets. Keep it available for brainstorming; no missing algorithm is counted against it.

**Distinguishing physical failure causes:** consequential when slip, resistance and a hidden latch require different next actions. AdaManip and Hidden Kinematics already demonstrate adaptive feedback solutions. Some explanations are observationally equivalent; diagnosis matters only when available interaction can distinguish them or different uncertainty changes the decision. RGB/depth/proprioception scope is feasible in simulation but physical sensing/jigs remain unqualified. **Demote if** ordinary history/belief-based recovery suffices, the causes imply the same useful recovery, or available actions cannot distinguish them. Not every failure needs a named causal diagnosis.

## Evidence ledger and disposition

This is a synthesis of previously qualified primary readings, not fresh version verification. Exact versions/depth/access limits reside in the [frontier](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/VLA_WAM_FRONTIER_2026-11-01.md), [critic ledger](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/CRITIC_FRONTIER_2026-11-01.md), [exemplar calibration](EXEMPLAR_CALIBRATION_2026-11-02.md), [latent-action audit](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/CRITIC_LATENT_ACTION_2026-11-01.md) and [skill-planning comparison](/home/nir-sassy/SAIL/Robot-Research-Directions/literature/CRITIC_ANTICIPATORY_SKILLS_2026-11-01.md). GPU deferral and inactive source projects persist. **Recommend discussing these three problems before designing solutions; none is selected or experimentally qualified by this report.**
