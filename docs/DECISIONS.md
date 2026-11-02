# Project decisions

## 2 November 2026 Complete source target and draft record checks

The user explicitly continued in this project. Traced the pinned loader/config and pre-action recording convention: future row `min(t+32,T-1)`, 32-action chunk with final-action padding, 16-action default execution. Preserve these source findings without asserting that actual training artifacts/checkpoint behavior have been reproduced. End clamping is distinct from action padding and can target the last pre-success observation.

Adopt separate nominal full-chunk forecast and prefix-plus-continuation outcome records. Keep early termination, missing images and setup-invalid measurements explicit. Do not put hindsight episode length or outcome labels into scorer inputs. The flat simulator-state API is insufficient as a claimed complete snapshot because controller/gripper state exists separately.

Implemented a small CPU-only candidate-record draft and synthetic fixture; 13 tests pass. The helpers check bookkeeping and declared state fingerprints, not real simulator integrity. [Source contract](COSMOS_FORECAST_CONTRACT.md) and [reading ledger](COSMOS_SOURCE_AUDIT_2026-11-02.json) preserve source revisions, ranges and unknowns. Next resolve checkpoint metadata and exact controller/snapshot inventory. No GPU, policy training, simulator, hardware run or PandaSim source change.

## 2 November 2026 Create a dedicated project

User request: keep all relevant documentation, create a separate project under `~/SAIL/<project name>`, initialize Git and investigate whether to reuse PandaSim, build from scratch or use an existing stack.

Decision: create `~/SAIL/World-Model-Decisions`. Copy the relevant research, critique, history, supplied Consensus text, PandaSim context and small executed diagnostics, with hashes and adjusted links. Keep the discovery workspace for direction comparison. No source evidence is moved or deleted. Local Git tracks the handoff; no remote publication is requested.

## 2 November 2026 Choose the first foundation

Select the released Cosmos Policy/RoboCasa pair for qualification, with a thin owned experiment harness. Reject scratch robotics-stack development and defer PandaSim runtime migration. The pretrained pair supplies the relevant visual/action interface without a new-domain training prerequisite. Exact source revisions, inspected files and open questions are in UPSTREAM_SOURCES.json; this is not runtime qualification.

Use the public Beyond Visual Quality package as an interface reference only. Its README explicitly says it lacks the full experimental infrastructure and has not validated real GPU inference. No upstream dependency was cloned or installed during the handoff. Code-only checkouts can follow the recorded plan when implementation begins; model downloads and GPU runs remain deferred.

## 2 November 2026 Add the latest integrity and opportunity objection

A newly encountered 30 October paper, 2610.41970v1,  reports limited repeatable selection headroom and an OpenGL-context corruption in its Cosmos/RoboCasa configuration. Add repeated candidate outcomes and rendering integrity to the qualification gate. Do not copy its headline into a universal failure claim or assume its claimed fix is available. The inspected release URL remains unresolved. Full source depth is recorded in STACK_DECISION.md.

## Scientific decisions carried forward

The user promoted the broader prediction-to-decision relationship. A ready method is not required. E1 evidence/evaluator attribution is first priority; E2 can share its bank. Min/Wei/Yuan and classical work occupy many underlying controls. Positive data-based solutions and direct outcome predictors are mandatory objections. The six experiments are conditional, not a committed matrix. Retain useful attributions or boundaries for joint brainstorming without requiring a repair or universal predictor.

No simulator, model, training, GPU or hardware experiment accompanies this project setup. PandaSim and VLA-Rule-Transfer remain intact, with historical studies closed.
