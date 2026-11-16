# World Model Decisions

**Single native-reach preparation correction,16 November2026:** The first fresh varied block finishes34 simulator executions with4/8 held starts,7/16 attained moving targets and5/24 native branch successes; no learning gate passes. Preserve all results and the CPU score-type correction. Under the same six-hour user authorization, run [one state-matched reach correction](docs/MUG_RELEASE_NATIVE_REACH_2026-11-16.md) on the same222–229 assignments: frozen native96 reach (six5-denoise/seed195/16-step queries each), then unchanged geometry grasp/carry/release/withdrawal. Max48 model queries/eight600s GPU2 jobs, eight720s prefix+26x240s branch/replay GPU1 jobs,34 simulator slots. tmux wmd-mr04-coordinator-01, same05:59:40UTC hard stop, durable checkpoints/PAUSE flag. Changed initialization is a separate cohort, not a predictor improvement or replacement. No new seeds, weights, policy training, gain changes, task/candidate sweep, fallback or automatic second preparation correction. All gates stay frozen; local predictor training remains conditional.

**Authorized six-hour mug-release study,16 November2026:** The user says continue the suggested study, at most six hours, with tmux persistence. Execute [the fresh varied qualification](docs/MUG_RELEASE_VARIED_BLOCK_2026-11-16.md): seeds222–229, scripted archived reach96+geometry grasp96+carry192, balanced rim/handle and radial±20mm/height0 or10mm. Three pose-servo release targets here/lower15/inward30, same opening schedule and common feedback withdrawal,24 branches+two fixed exact replays and eight prefixes; max34 simulator jobs, fresh locked idle GPUs1/2. UTC hard stop05:59:40, no new jobs after05:49:40; tmux socketwmd, sessionwmd-mr03-coordinator-01, durable checkpoints/PAUSE flag, no failed-slot retry. Native600-action utility unchanged; preserve preparation failures and distinguish privileged static geometry from a qualified visual baseline. Only passed independent qualification permits separately frozen local predictor/scorer training under the suggested study; no policy training, new weights/downloads, physical actuation, replacement cases, old-allocation relaunch or automatic parameter sweep.

**Completed mug-release feasibility,16 November2026:** [Report](diagnostics/mug_release_servo_2026-11-16/README.md), [concrete study](docs/MUG_RELEASE_PREDICTOR_STUDY_2026-11-16.md). Preserved literal-tail cohort0/24 primary success exposes inadequate withdrawal; separate common robot-pose continuation yields16/24, with fixed here/lower/inward5/8,5/8,6/8 and measured ceiling6/8. Actual32/64-step physical future readouts also6/8. No native headroom beyond fixed inward; do not train on this bank to claim prediction benefit. Two cohorts closed,52 simulator executions total: four exact replays,29,282 audited commands/208 admissions,20 prior hashes unchanged,55 owned jobs terminal (one preserved calibration-gate coordinator failure), GPUs1/2 idle. No predictor/Cosmos/judge calls, weights or training. Preserve early-success calibration amendment and cross-runtime arithmetic audit note. Next is only a prospective24-branch fresh varied release opportunity check; the84-branch matched P0/P1/direct/geometry learning pilot remains unrun. Old open/hold comparison stays paused; no automatic new states, training or third cohort.

Completed15November: [saved-plan representation screen](diagnostics/action_encoding_2026-11-15/README.md). Removing action-copy differences gives a small8.6% effect-error improvement, below the20% screen; one tied-utility choice changes and cached success remains6/12.146 calls audited; zero new task trials. All jobs terminal. New task trials remain paused.

Paused by user for research-value reassessment: [same-state release/future comparison with identical follow-up commands](docs/RELEASE_COMPARISON_2026-11-15.md), authorized15November. All predictions and initial scores will be sealed before new task outcomes.

Completed 15 November: [post-pickup diagnosis and working reference plans](diagnostics/placement_repair_2026-11-15/README.md). Four of eight origin/grasp cells complete; three provide upright, steady references. All runs are terminal; prediction-quality/selection gains remain untested.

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

Latest,15 November: the [rim/handle full-task comparison is complete](diagnostics/grasp_completion_2026-11-12/README.md). All36 new trials are valid: original+hold3/12, rim0/12 and handle0/12, versus3/12 cached ordinary-original completions. All24 targeted grasps still lift/hold at handoff, but later continuation fails;22 never enter the placement region, and two close cases do not satisfy placement and withdrawal together. One handle endpoint is2.2mm outside the frozen position limit. All49 jobs terminal, used GPUs idle; full-task utility and grasp success stay separate. Better-future selection remains unmeasured; allocation closed.

Earlier,12 November: the [grasp approach/timing comparison is complete](diagnostics/grasp_approaches_2026-11-12/README.md). All36 new trials are audited:9 successes/27 failures. Delayed closing and two lateral/delayed plans match the original success rate at each of four starts; every selector gives3/12. The fixed scorer keeps the original plan even with actual future evidence: image error improves78% and hand-position readout error59.3→3.7mm, but choices stay unchanged. Lateral movements differ by only2–8mm; stronger action diversity needs a short physical calibration before another full-task batch. This development bank cannot establish a success benefit from better predictions. All63 jobs terminal;117 CPU tests and13 contract diagnostics pass.

Earlier,11 November: the [independent comparison block is complete](diagnostics/independent_cases_2026-11-11/README.md):24 valid new trials from four fresh starts,6 successes/18 failures. Both5/20-step plans have identical measured success rates within each start, so every selector obtains3/12 chosen continuation successes. The frozen no-opportunity gate left further future-evidence inference unrun. This does not answer whether better predictions help generally; the next design should change action alternatives before more collection. All43 owned jobs are terminal;114 CPU tests pass.

Earlier,11 November: the [fixed-action forecast/value comparison](diagnostics/fixed_action_forecast_2026-11-11/README.md) found mixed forecast fidelity and no gain from extra forecast/value sampling in its averaged rule. The [preceding outcome comparison](diagnostics/coffee_sampling_2026-11-11/README.md) found one informative development start, where the twenty-step joint plan improved success. Joint action/future/value changes do not isolate prediction quality.

Earlier,10 November: the [coffee grasp comparison is complete](diagnostics/coffee_plan_comparison_2026-11-09/README.md):48 audited runs,13 successes/35 failures. Only one of four starts has differing candidate success means, and no alternative beats keeping the original plan. A successful grasp can still end in a later placement/withdrawal failure. All24 exploratory picture labels are fixed; limited judge coverage prevents predictor-versus-scorer attribution. The [frozen protocol](docs/COFFEE_PLAN_COMPARISON_2026-11-09.md), preserved controls and sensitivity audits define the limits; no learned repair or further campaign is established.

Earlier,9 November: the [24-branch replanning control](diagnostics/replanning_control_2026-11-09/README.md) and independent analysis are complete. Finishing the old plan and using a fresh plan for16 commands both succeed12/12 on four development starts. The earlier fresh32 version succeeded6/12 on the same candidate/starts/streams. Earlier feedback recovers the two previously failing starts here; no binary-success advantage between the new choices is measured. Forecast/execution alignment and useful choice opportunity remain the next research-design questions.

Earlier9 November: the [later-decision pilot](diagnostics/contact_decisions_2026-11-08/README.md) completed all36 branches and automated checks:18 success,18 failure, all valid with matched nominal futures. Each of four starts still has unanimous outcomes across its three plans/three continuation streams, so no observed within-start success-selection headroom exists. Failed runs withdraw without ever contacting STOP; successful runs contact it and then withdraw. The next research decision concerns useful different action proposals before scoring improvements can be tested. DGX is the active compute context; software equivalence remains a working assumption.

Earlier: the [comparison-bank milestone](docs/NEXT_COMPARISON_MILESTONE.md) completed72 principal episodes and six technical repeats, all successful. Its early-picture rating exercise is retired. The [suitability audit](diagnostics/review_suitability_2026-11-08/README.md) preserves that result and the review-design limitation. Visual attribution remains unresolved.

Earlier: [5 November DGX pilot](diagnostics/dgx_pilot_2026-11-05/README.md) executes full closed-loop tasks (two successes in three fixed cases) and four candidate replays. Both candidates succeed twice; strict endpoint image repeatability still fails. The later bounded exploratory bank uses its own prospective admission allowance; strict qualification remains unpassed.

Earlier: [DGX execution evidence](diagnostics/dgx_limits_2026-11-04/README.md) establishes full BF16 reference inference, repeatability and actual action replay on V100. GPU0 is excluded after an unresolved FP32-error/telemetry incident. Broad scientific qualification remains open; keep the explicit reference profile identifiable.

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
