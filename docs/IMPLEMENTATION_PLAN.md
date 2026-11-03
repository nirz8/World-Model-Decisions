# Bounded implementation plan

**3 November 2026 update:** the user authorized modular Docker integration and GPU qualification. The earlier deferral statements below describe the 2 November handoff and are superseded for this bounded engineering stage. See [current architecture](ARCHITECTURE.md), [new source/asset audit](RUNTIME_SOURCE_AUDIT_2026-11-03.md), [next runtime stage](NEXT_RUNTIME_STAGE.md) and the root current state. Policy training and large experiment campaigns remain outside this allocation.

The first deliverable is a trustworthy matched candidate bank, followed by a controlled evidence/evaluator comparison. We do not need to build a new robotics stack or train a policy. No robotics backend or collector is implemented. The source target trace and draft CPU record checks are complete; the remaining qualification stages below are still open.

## Stage 0 Source and record qualification

Source reading and CPU fixtures proceed while GPU work remains deferred. Completed: [nominal target/pre-action/end-clamp trace](COSMOS_FORECAST_CONTRACT.md), proposed snapshot inventory, and 13 [record tests](../diagnostics/candidate_contract/README.md). Open: immutable checkpoint metadata, full instantiated controller/state coverage and the rendering-fix release audit.

- Completed source trace: the image target is min(t+32,T−1), with pre-action observation rows and separate final-action padding. Verify actual dataset/checkpoint metadata against this convention. Keep that target distinct from the official 16-action execution prefix and eventual episode success.
- Pin checkpoint revision, statistics, text embeddings and preprocessing together. The current repository pins are established; the checkpoint revision, access and complete runtime lock are not.
- Complete the execution contract: controller type/rate, action repetition, coordinate frames, normalization/clipping, gripper semantics, seven-to-twelve-coordinate conversion, observation timing and termination.
- Specify separate candidate and outcome records. Validate action/future pairing, finite scores, stable ties, identifiers, missing observations and label exclusion using a fake backend. A fixture is not a simulator qualification.
- Specify the simulator snapshot inventory. MuJoCo positions alone may omit controller goals/integrators, warm-start/activation state, task wrappers, counters, random generators and rendered/cached observations. Determine what must be captured or reconstructed for this particular source version.
- Locate and inspect the October 30 audit's claimed rendering detector/fix if released. Until then, write an independently justified integrity check rather than assuming a patch is installed.

## Stage 1 Runtime qualification when GPU work resumes

Use an isolated upstream environment, with official Cosmos and RoboCasa revisions from UPSTREAM_SOURCES.json checked out under ignored `external/`. Keep all patches in a recorded project-owned patch series or upstream branch; never silently edit a dependency. Model downloads and assets stay outside Git. Validate actual GPU support, memory and end-to-end latency on the intended serial candidate-generation path; official base-inference memory is not a planning budget.

Start with a small, predeclared development panel to check plumbing. Confirm the unmodified direct policy is competent on that panel, with original preprocessing and scoring. Separately qualify the actual serial joint action/future/value path, decoding, output slots and preprocessing; direct-policy success does not qualify that path. Capture a branch and replay an identical action/continuation repeatedly, measuring start-state and observation differences and outcome repeatability. Qualification repetitions are engineering evidence, not sufficient statistical power for a paper. Deterministic replay uses identical restored state and random streams. Stochastic outcome estimation uses a separately declared distribution of random streams; do not conflate these two tests.

Compare rendering before/after restore and model inference, test the real context lifecycle and preserve invalid attempts. Do not call a frozen-looking frame healthy merely because it matches a hash. If integrity cannot be established, do not interpret poor action choice as a world-model defect.

### Proposed qualification budget and acceptance

Before installation, freeze the backend-specific numeric tolerances and exact controller/snapshot inventory from source. Use a proposed cap of two engineering days after dependency/access availability, with at most three development states, two candidates per state and three identical-stream replays per candidate for the initial restoration check. This is a planning cap, not authorization to launch GPU work. Allow one diagnosed repair and repeat of a failed qualification boundary; a persistent failure returns to the stack decision rather than starting a task sweep.

Acceptance requires identical task/episode identities, counters/latches and restored random-stream hashes, all declared numerical state fields within the frozen tolerances, complete source-time/action records, and consistent replay behavior under the declared deterministic contract. Rendering additionally needs a known-scene validity check and a context-lifecycle/sentinel check or justified equivalent; hashes alone are insufficient. Do not loosen tolerances after observing downstream success. A separate small stochastic-outcome pilot estimates variation; it does not establish a precise selection ceiling.

## Stage 2 Frozen candidate bank

Choose starting states by a declared development procedure, not by looking for the model's worst failures. Reserve a separately defined confirmation population; do not filter test states because all candidates share an outcome. Use a frozen proposer and sampling schedule. Hash raw and preprocessed conditioning inputs, identify/reset any persistent model cache, and declare independent versus deliberately coupled candidate sampling streams. Assert that conditioning and simulator state do not change during serial generation. Generate each candidate without changing the environment, then execute from the restored branch with a fixed continuation and separately controlled random streams.

Separate two questions that share data but have different targets:

- **Forecast fidelity:** the realized image must correspond to exactly the action prefix/full sequence and time predicted by the model. Source establishes a nominal 32-action target with episode-end clamping. A full-chunk arm supplies a nominal reference only where matching observation/execution can be qualified; explicitly retain early termination, missing images and hindsight-length restrictions.
- **Decision utility:** the outcome can be eventual task success under a specified continuation. A frame at the prediction horizon need not contain enough information to identify that outcome. Realized-image insufficiency is a result about this information contract, not necessarily a bad world model.

Estimate repeatable opportunity before a large bank: repeated outcome estimates, a held-out-repeat or cross-fitted oracle, and an uncertainty unit aligned to originating episodes/tasks. Different actions need not lead to reliably different outcomes. Low opportunity is preserved as evidence, not repaired by silently replacing the panel.

## Minimum records

| Record | Required content | Access |
|---|---|---|
| Run manifest | Source revisions/patches, dependency lock, model/statistics hashes, device/runtime, protocol version | All analysis |
| Branch | Task/episode/state IDs, snapshot hash, source times, observation preprocessing, history, instruction, restoration checks | Legal observation/history to scorers; privileged snapshot kept separately |
| Candidate | Candidate ID, sampling seed, model ID, proposed and converted actions/units, paired future images, forecast target time, optional native value | According to frozen scorer input whitelist |
| Execution | Actual commands, executed prefix, early termination, continuation ID/seeds, realized time-aligned images, repeat ID, validity reasons | Evidence analysis; never a deployable selector input |
| Outcome | Declared utility, source-timed completion, repeat-specific result and censoring/invalidity | Evaluation labels and explicitly budgeted development training only |
| Split | Originating episode/state family and development/confirmation assignment | All analysis; predicted/realized pairs remain together |
| Score | Evaluator/version/training split, input arm, finite score, tie policy, candidate ordering | Selection and comparison |

Keep large images/traces outside Git with hashes and relative artifact paths. Small synthetic fixtures may be versioned. Missing data are never filled with an invented failure label.

## Stage 3 Experiment 1 and optional Experiment 2

Use one fixed existing evaluator and one shared stronger evaluator fitted on balanced predicted/realized development inputs. Preserve pair/group splits and count each underlying outcome label once. Domain-specific adaptations are separate controls. Match supervision and permitted inputs with a direct history-and-action outcome predictor. A native Cosmos value is a separate model output/control; do not assume its API can score an arbitrary realized image without qualification.

Report both evidence sources, all states, the fraction with defined within-state AUC and the candidate opportunity estimate. Retain domain shift, finite evaluator capacity and horizon ambiguity as alternative explanations. A stronger evaluator exploiting unchanged predictions supports an extraction limitation; it does not prove the representation is universally sufficient.

E2 can reuse these records for error location and nested candidate counts. Later stages—search/selector crossing, execution intervention, uncertainty and prospective upgrade forecasts—are conditional. No six-experiment matrix, policy fine-tuning or large data collection is committed.

## Stop or revise criteria

- Restore/render failures: fix measurement first, with no model-quality interpretation.
- No reliable candidate opportunity: report that scope and reconsider the scientific slice before collecting a large scorer dataset.
- Direct history/action prediction captures the benefit: investigate whether imagined futures provide incremental value under matched information/data.
- Realized futures cannot support the declared utility: reconsider the prediction horizon and available information.
- A useful reproducible attribution emerges: retain the problem and brainstorm a method. A repair or cross-task gain forecaster is not required to take that next intellectual step.
