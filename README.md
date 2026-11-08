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

Use the released **Cosmos Policy with its compatible RoboCasa fork** as the first simulator/model foundation, surrounded by a small project-owned experiment harness. Keep the official environment, action convention and preprocessing together. Pinned sources and the first container integration are available; full model/environment behavior remains unqualified. Pinned repository revisions and open dependency questions are in [UPSTREAM_SOURCES.json](docs/UPSTREAM_SOURCES.json).

Do not build a simulator or world model from scratch. Do not migrate PandaSim runtime packages now. Retain PandaSim as a later Panda-validation backend, with a [conditional capability migration plan](docs/PANDASIM_MIGRATION_PLAN.md). Its existing V5 policies are not compatible Cosmos checkpoints.

## Integration and qualification

Latest,8 November: the [comparison-bank milestone](docs/NEXT_COMPARISON_MILESTONE.md) finished all four blocks on5 November:72 principal episodes and six technical repeats, all successful. There is no observed binary-success selection headroom. The user finds the early similar stills insufficient for review; that rating exercise is retired. The [suitability audit](diagnostics/review_suitability_2026-11-08/README.md) records the 1.6-second snapshot versus13–19-second completion mismatch and preserves the positive results. Visual attribution remains unresolved; reconsider the decision distribution/evidence contract before more allocation. DGX software equivalence remains a working assumption while5090 validation waits.

Earlier: [5 November DGX pilot](diagnostics/dgx_pilot_2026-11-05/README.md) executes full closed-loop tasks (two successes in three fixed cases) and four candidate replays without5090. Both candidates succeed twice; strict endpoint image repeatability still fails. The later bounded exploratory bank uses its own prospective admission allowance; strict qualification remains unpassed.

Earlier: [DGX-first execution evidence](diagnostics/dgx_limits_2026-11-04/README.md) establishes full BF16 reference inference, repeatability and actual action replay on V100. [Minimum 5090 allocation](docs/MINIMUM_5090_PLAN.md) now centers on native-baseline validation; routine model calls need not automatically move there. GPU0 is excluded after an unresolved FP32-error/telemetry incident; GPU1 runs the successful BF16 profile. Research collection remains unqualified.

The first code integration is available: separate Docker images for the CPU core, pinned RoboCasa simulator and Cosmos model, with explicit Python ports and versioned semantic contracts. Read the [architecture](docs/ARCHITECTURE.md), [source/asset audit](docs/RUNTIME_SOURCE_AUDIT_2026-11-03.md), and [next runtime stage](docs/NEXT_RUNTIME_STAGE.md). `configs/qualification.json` remains unqualified until model, replay and rendering evidence is recorded.

The [forecast contract](docs/COSMOS_FORECAST_CONTRACT.md) resolves nominal 32-step prediction, 16-step execution and end-clamped pre-action targets. The [earlier13-test record diagnostic](diagnostics/candidate_contract/README.md) remains a synthetic bookkeeping check. The new core adds semantic-interface, asset-integrity and job-record checks. Both Docker images build; all 21 CPU tests and local CUDA/primitive EGL checks pass. See [executed qualification results](diagnostics/integration_2026-11-03/README.md). Full model inference and engineering replay have now run on DGX; no policy training or real robot experiment has run.

```bash
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B -m unittest discover -s diagnostics/candidate_contract -p 'test_*.py' -v
python3 scripts/bootstrap_sources.py
docker compose build core sim
docker compose run --rm core
```

`external/`, `models/` and `outputs/` are ignored. Git is local; no remote publication is authorized. The original positive JEPA/DINO 36/36 result and numerical logic diagnostics are preserved without reinterpretation.
