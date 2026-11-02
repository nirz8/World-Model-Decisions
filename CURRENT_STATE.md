# Current state

Updated 2 November 2026. The user explicitly separated this investigation from general research-direction discovery and requested complete documentation, a local Git project and an investigated stack choice. This repository is the active home for this specific question; `/home/nir-sassy/SAIL/Robot-Research-Directions` remains the discovery workspace.

## Scientific position

The prior bounded goal-pursuit task is complete: primary-source qualification, six conditional experiments, dedicated criticism and cheap CPU logic checks. This does not mean the fundamental question is answered or an algorithm is selected.

First investigate missing prediction evidence versus evaluator limitations. Min's endpoint substitution, Wei's planner/query controls and Yuan's candidate studies are close prior work. The potential value is a consequential attribution or boundary in a current WAM, not novelty of the diagnostic table. A useful result can justify method brainstorming without already supplying a repair or passing every later experiment.

A new 30 October preprint, 2610.41970v1, adds close prior work on Cosmos/RoboCasa candidate selection, repeated replay and rendering integrity. Its narrow audit reports uncertain repeatable selection headroom. Read the [stack decision](docs/STACK_DECISION.md) before treating the earlier Yuan panel as a guaranteed opportunity. The new paper's claimed code release was not located in this bounded check; its findings have not been reproduced here.

## Stack choice

Selected foundation for qualification: official Cosmos Policy + the official-recipe RoboCasa fork, pinned in docs/UPSTREAM_SOURCES.json. Develop only the small experiment harness needed for matched candidate evidence. No scratch simulator/model, no immediate PandaSim migration, and no dependency installation or clone has occurred. The minimal Beyond Visual Quality release is an interface reference, not a complete experimental stack.

PandaSim remains read-only context and a potential later hardware-facing backend. Its wrist RGB/state32, h4 × 5 planner-mediated V5 commands differ from Cosmos/RoboCasa's camera/action conventions. Scene restoration does not establish arbitrary mid-episode replay equivalence. See the conditional migration plan.

## Executed evidence

Imported stdlib checks demonstrate a possibility: success-prediction accuracy 91→99%, Brier 0.082→0.019701 and AUC 0.91→0.98 while the highest-scored action switches success→failure. They also check candidate-count effects and continuation mismatch. These are constructions, not trained-model findings.

The positive supplied-candidate JEPA/DINO result remains 36/36 for both. The script and source artifact are copied together with hashes. No new inference, simulator, training, GPU or hardware run occurred in this handoff.

## Next step

Resolve the exact Cosmos forecast timestamp from its training loader/configuration and draft the candidate-bank/branch contract in [IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md). The official RoboCasa recipe generates32 actions and executes 16; matching the frame target to the executed intervention cannot be assumed. Source inspection and CPU schema fixtures can proceed without GPU work. GPU deferral still stands.

No automatic goal resumption is encoded by these files. The previous research/design goal was marked complete; a new chat should use the user's new instructions to define its next bounded task.
