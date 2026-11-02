# World Model Decisions

**What makes an improvement in world-model prediction translate into better physical decisions, and when does that transfer break down?**

This is the dedicated investigation project separated from [Robot Research Directions](/home/nir-sassy/SAIL/Robot-Research-Directions/README.md) on 2 November 2026. We are qualifying a research problem and its first experiments; no new algorithm or publication claim is established.

Start with [CONTINUE_HERE.md](CONTINUE_HERE.md), [CURRENT_STATE.md](CURRENT_STATE.md) and [AGENTS.md](AGENTS.md). The [documentation map](docs/README.md) separates active decisions from imported history.

## First investigation

Distinguish a world model that omits useful outcome evidence from an evaluator that cannot use evidence already present. Compare predicted and matched realized futures for identical candidate actions, using controlled evaluators. Analyze errors that change the selected action on the same bank. The remaining experiments are conditional extensions, not a committed six-experiment matrix.

- [Full experiment program](literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md)
- [Primary claim audit](literature/CONSENSUS_CLAIM_AUDIT_2026-11-02.md)
- [Dedicated scientific critique](literature/PREDICTION_DECISION_EXPERIMENT_CRITIC_2026-11-02.md)
- [New stack and literature qualification](docs/STACK_DECISION.md)

## Engineering decision

Use the released **Cosmos Policy with its compatible RoboCasa fork** as the first simulator/model foundation, surrounded by a small project-owned experiment harness. Keep the official environment, action convention and preprocessing together. This is a source-qualified choice, not a locally validated installation. Pinned repository revisions and open dependency questions are in [UPSTREAM_SOURCES.json](docs/UPSTREAM_SOURCES.json).

Do not build a simulator or world model from scratch. Do not migrate PandaSim runtime packages now. Retain PandaSim as a later Panda-validation backend, with a [conditional capability migration plan](docs/PANDASIM_MIGRATION_PLAN.md). Its existing V5 policies are not compatible Cosmos checkpoints.

## Latest source and CPU qualification

The [forecast contract](docs/COSMOS_FORECAST_CONTRACT.md) resolves the nominal 32-step target,16-step execution prefix and end-of-episode target clamping. A [draft record prototype](diagnostics/candidate_contract/README.md) has 13 passing CPU tests for pairing, scorer inputs, splits and execution/observation matching. Source inspection and fake-backend checks do not qualify a real rollout.

## What is available

The repository contains research notes, criticism, source provenance, an implementation plan and small executed CPU logic checks. It contains no installed robotics stack, model checkpoint, training data or new robot result. The positive earlier JEPA/DINO 36/36 supplied-candidate check is preserved.

```bash
python3 diagnostics/prediction_decision_logic/checks.py
```

This command runs constructed numerical examples and reads the copied positive artifact; it does not run inference or simulation. Large artifacts and future upstream checkouts belong in ignored directories. Git is local; no remote publication is part of this handoff.
