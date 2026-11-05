# Modular experiment architecture

Latest5 November allocation: [the comparison-bank milestone](NEXT_COMPARISON_MILESTONE.md) proceeds under a declared software-equivalence assumption while native5090 validation waits. `run_comparison_bank.py` adds bounded two-origin blocks, separate technical repeats, prospective development admission for tiny initial RGB variation, and private full-state capture at32. Offline outcome-blinded review exports and paired analysis keep outcomes outside judge/model inputs. Strict qualification flags remain false; this new exploratory allocation does not rewrite earlier evidence.

Decision, 3 November 2026: use independently built batch workers and versioned artifacts. Keep robotics and model dependencies outside the CPU experiment core. Run workers serially initially; do not add a message broker, web API, ROS, or a distributed scheduler before the experiment needs one. Containers are the execution boundary (Docker builds, plus qualified SIF conversion on DGX), Python protocols are the implementation boundary, and recorded semantics are the scientific compatibility boundary.

```mermaid
flowchart LR
  C[CPU coordinator and frozen plan] --> S[Simulator worker]
  S --> O[Legal observation artifacts]
  O --> M[Model worker]
  M --> B[Paired full actions and predicted futures]
  B --> S
  S --> R[Realized observations]
  S --> P[Private state and outcomes]
  B --> E[Scorer worker]
  R --> E
  E --> Q[Selector]
  Q --> A[CPU paired analysis]
  P --> A
```

The bounded DGX engineering path now exchanges legal observation and full paired candidate bundles, replays an actual candidate, and runs CPU diagnostic scoring. It remains short of a qualified research collector: native model parity, strict rendered replay, task coverage and learned evaluator design remain open. The5 November reference-profile pilot completes tasks in two of three fixed starts and exercises four paired candidate replays; it does not qualify the main experiment. See MINIMUM_5090_PLAN.md and the dated DGX-limit evidence.

| Layer | Owned interface | First implementation | Replacement rule |
|---|---|---|---|
| Simulator | reset / observe / step / close; separately qualified restoration capability | Pinned RoboCasa + robosuite in `wmd-sim` | Match observation/action semantics or provide a versioned converter; rerun restore/render qualification |
| Model | immutable observations + instruction + candidate seed → paired full action/future/value | Source-integrated Cosmos adapter in `wmd-model` | Preserve full pairing and output time; rerun joint-path qualification; changing training domain is a scientific change |
| Scorer | legal evidence → finite scores | CPU image-change diagnostic and a separate native-value arm; learned/task evaluator remains open | Specify input whitelist, fitted supervision budget and domain; no privileged outcome mount |
| Selector | IDs and finite scores → ID | Stable first-in-bank argmax | Explicit tie and aggregation rule; no silent changes to the candidate set |
| Outcome | executed trajectory and privileged task evidence → utility/status | Actual32-step engineering replays and private terminal success; scientific utility/continuation remains unqualified | Same utility and continuation across compared arms |
| Storage/analysis | versioned JSON manifests and content hashes | Exclusive-write manifests; earlier candidate-record diagnostic | Immutable runs; grouped split and forecast matching checks remain mandatory |

`ports.py` has no simulator/model imports. Plugins are selected by trusted `module:Class` references in the run configuration; third-party adapters can be installed in their own image without importing their dependency stack into the coordinator. Plugin names are operator configuration, never executable instructions from an artifact. Shape compatibility is insufficient: base/world frames, normalization, control rate, image orientation and horizons must match. The first observation and action contracts are explicitly Cosmos/RoboCasa-specific.

`configs/qualification.json` describes the first development boundary, not a research result. Its qualification status is deliberately `unqualified`. `require_collection_ready` rejects absent qualification references. These are guardrails for the future collector, not an assertion that every manual command is centrally enforced. Full-chunk forecast comparison and prefix utility are different plan purposes.

## Container boundaries

The additional lab-amd workstation motivates separate future AMD simulator and ROCm scorer profiles, with unchanged semantic artifacts. No such profiles or cross-host transport are implemented yet; the current Compose GPU reservations and render probe are NVIDIA-specific. Retain CUDA Cosmos first. See [AMD suitability and qualification conditions](AMD_WORKSTATION_ASSESSMENT.md).

- `core`: stdlib CPU tests and plan validation; no GPU or model dependencies.
- `sim`: MuJoCo 3.2.6, pinned RoboCasa/robosuite source, scientific dependencies. GPU access is for EGL rendering. Sources are baked into the image; large kitchen assets are separately provisioned and hashed; `compose.assets.yaml` mounts the assembled tree read-only without rebuilding the simulator image.
- `model`: upstream Python3.10 / CUDA12.8 / Torch2.7 frozen-lock profile, with recorded import/checkpoint patches. The native image builds and passes CPU imports on RTX5090; native GPU execution is awaiting an idle window. The separate BF16 Torch reference profile already executes on DGX.
- A future scorer can use `core` for simple scores or its own image for learned evaluation. It must receive only exported legal evidence. Do not mount the whole private run directory into that worker.

Inference workers have network access disabled, no published ports, read-only root filesystems and bounded writable temporary/output mounts. Runtime model assets are mounted read-only. Provisioning is a separate explicit network operation. No host Docker socket, credentials directory or entire home directory is mounted. One GPU device is selected through `WMD_GPU_DEVICE`; no assumption that eight GPUs' memory pools into one device. Compose device reservations follow [Docker's documented interface](https://docs.docker.com/compose/how-tos/gpu-support/).

Source pins live in `sources.lock.json`; model revisions and content hashes in `assets.lock.json`. Build logs, images and future runs are ignored artifacts. Base image tags and simulator transitive packages become fully recorded by image digests and the measured package freeze; this first scaffold is not a claim of a bit-reproducible OS build. The model uses the upstream `uv.lock` with `--frozen`; changes to GPU profiles must be documented and independently qualified.

## Upstream changes and deliberately limited adapters

`patches/0001-defer-unused-training-checkpoints.patch` changes two eager training-checkpoint resolutions to URI strings in the experimental configuration declarations. Otherwise merely importing RoboCasa configuration can request unrelated base-video and ALOHA weights before the inference loader overrides its checkpoint. The project loader supplies the selected policy file and overrides the tokenizer path explicitly. The patch is applied only to the image copy, not the source checkout. Training behavior under this patch is not qualified; this is an inference image.

The model adapter reuses official observation preprocessing, statistics loading and joint generation. It retains all 32 actions, without default 16-step truncation. It verifies artifact hashes before deserialization, requires a precomputed instruction embedding, and does not invoke an online text-encoder fallback. It loads the verified embedding dictionary into the same upstream cache directly because upstream initialization writes a lock adjacent to the pickle, incompatible with read-only assets. This deviation is explicit and still needs runtime parity validation. No learned weights, action denormalization formula or image transformation is modified here.

The simulator adapter mirrors the source constructor and action conversion. It does not pretend to implement complete snapshots: `restore` raises. The next step qualifies fresh-process reconstruction and identical recorded-prefix replay before considering a selective snapshot optimization. PandaSim remains a conditional future backend; no migration is currently justified.

## Preparation utilities

The stdlib kitchen provisioner separates immutable archive/tree identities from source pins, leaves external checkouts clean, and exposes a read-only Compose override. The host job runner records bounded commands and optionally survives SSH disconnection through a dedicated tmux server. It is not a scheduler or a Docker-container lifecycle manager. These utilities do not add model/simulator imports to the CPU core. See [operation and limits](PRE_GPU_PREPARATION.md).

## DGX execution backend

Docker-derived Singularity images execute without changing DGX Docker restrictions. The initial core/simulator images and later pinned Torch2.7+CUDA12.6 base are hashed; the active model profile adds a read-only versioned Python environment and explicit patched source. A sealed equivalent Docker recipe builds locally; its first DGX SIF conversion timed out during compression, before runtime checks. The mounted deployment remains the executed working profile. Model, simulator and scorer remain separate workers joined by versioned files.

Full BF16 reference inference works on V100, including the official initialization flags. Independent mathematical operator checks and exact repeated outputs do not establish equivalence to native TE. The minimum5090 stage is currently a native/reference validation comparison, with routine generation onDGX conditional on that result. CPU diagnostic scoring does not establish an implemented learned/task evaluator.

The bounded observe/infer/execute16/reobserve coordinator now runs on DGX in `scripts/run_dgx_pilot.py`. Separate fresh-process simulators and resident-model workers use atomic immutable messages, disjoint legal/private mounts and independent time/query caps. Four candidate branches separately execute the full32 forecast before fixed16-step continuation. Initial states match exactly at the selected origin, but endpoint RGB is not exact across repeats. Keep research collection unqualified. See the [pilot evidence](../diagnostics/dgx_pilot_2026-11-05/README.md).

The simulator needs explicit driver-library binding plus read-only XML and offscreen-context cleanup patches. Physics and repaired post-prefix rendering repeat in the fixed kitchen; initial images differ slightly. Keep scientific collection unqualified. GPU0 is excluded after unresolved anomalous telemetry following the FP32 control; GPU1 ran the successful BF16 path normally. Selection conventions are not hardware partitions.

The Singularity process-tree timeout check passed. Docker workers own immutable IDs and clean up only their own container; dedicated CPU-limited builders are stopped separately. No daemon-wide pruning, existing-process termination, host permission change orGPU reset is allowed. Native/reference comparison on5090 requires an immediately idle device. See CURRENT_STATE.md for current jobs and authorization.
