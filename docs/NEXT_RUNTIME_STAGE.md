# Next stage: qualify the native model/environment boundary

Plan updated 3 November 2026. The user authorizes code integration and GPU checks and selected the RTX5090 machine for full qualification. The reusable SSH connection now works and the isolated checkout exists at `/home/nirsassy/SAIL/World-Model-Decisions`. Docker socket access is denied for the account and the GPU is currently heavily occupied. See [remote preflight](REMOTE_RUNTIME.md); the user selected **file preparation only for now** and **waiting for a free GPU window**. The runtime stages below are deferred until Docker access and that window are available. Local CUDA and primitive EGL checks passed; policy training, large experiment sweeps and hardware experiments are not part of this stage.

## 1. Reproduce the container foundation on the 5090

Inspect host GPU/driver/free memory, Docker/NVIDIA toolkit, disk and current jobs without modifying their state. Copy the project source/configs/patches and bootstrap the pinned upstream repos. Do not copy credentials or another project's runtime. Build the model image against the official frozen cu128/Torch2.7 profile; record source/patch hashes, resulting image digest and package freeze. Run the GPU arithmetic test and import/kernel probes for Torch, transformer-engine, flash-attn and NATTEN before loading the policy. A BF16 matmul under local Torch2.11/CUDA13 does not qualify the different model runtime. Blackwell compatibility of this older binary stack remains an empirical check.

```bash
python3 scripts/bootstrap_sources.py
docker compose --profile model config --quiet
docker compose build core sim model
docker compose run --rm core
docker compose run --rm model python -m wmd.cli gpu-probe --output /outputs/model-gpu.json
docker compose run --rm sim python -m wmd.cli sim-import-probe --output /outputs/sim-import.json
docker compose run --rm sim python -m wmd.cli render-probe --output /outputs/render.json
```

Unique output paths are required for repeat runs. Set `WMD_GPU_DEVICE`, `WMD_UID` and `WMD_GID` for that host. The commands launch short jobs, not services. If the frozen model profile cannot execute on 5090, diagnose the failing wheel/kernel first. A cu130 profile is an available upstream alternative, but switching profiles creates a new runtime qualification; do not silently present it as H100/Torch2.7 reproduction. V100s are not an automatic fallback for BF16/modern-attention code.

## 2. Resolve and provision assets explicitly

The user granted tokenizer access; the repeated local dry run and authenticated hash lookup passed. Target-machine account access still needs checking. Do not ask for repeat license acceptance if the same account already has access. Exact revision and SHA256 are now saved in `configs/assets.lock.json`. Then `scripts/provision_models.py --download` fetches the selected policy/statistics/embeddings/tokenizer and verifies hashes. Default invocation is a dry run. No training dataset is needed. The four inference assets total roughly 4.9 GB; download size is not inference VRAM.

Provision RoboCasa textures/fixtures/object assets outside Git using the pinned downloader's registry. It advertises roughly 5 GB and skips the largest AI-generated object package. Record actual archive URLs, byte sizes, SHA256 and extracted tree identities; provision a dedicated simulator image/asset mount without changing the read-only source checkout. The published links are mutable external asset endpoints, so code pins alone do not pin scene content. Prepare the exact mount layout against XML relative paths before creating environments. No new large kitchen assets were downloaded in the source/scaffold step.

## 3. One environment and one joint model call

Instantiate `TurnOffMicrowave`, layout/style1/1, seed195, official 224×224 cameras, image orientation, 20 Hz, native controller and 10 settling steps. Log actual composite and part controller classes, action splitting, gripper class, base mode, model dimensions and timers. Confirm the reconstructed arm configuration against the official fixed pickle using a restricted data-only inspection. Export raw observations and metadata; no labels or privileged state enter the model worker.

Load the verified frozen model in a separate process/container with network disabled. Confirm the task instruction exists in the pinned embedding dictionary. Run one serial joint 32-action/future/value sample. Record raw/preprocessed input hashes, RNG settings, exact output keys/camera slots, shape/range, full action chunk, sampled seed, peak allocated/reserved/device memory and elapsed time. Compare the adapter path with the official joint path using identical legal inputs/seeds and a predeclared tolerance; distinguish standard direct policy from joint decoded-future generation. Do not truncate to 16 before saving the pair. Capture and audit the actual future image domain before adding scorer interfaces.

Exit model worker before sim replay on the initial serial path. Process isolation reduces shared OpenGL/model lifecycle coupling but does not prove rendering integrity. Test same-scene images and the known-motion sentinel across both job ordering and environment teardown/recreation. Do not interpret poor images or actions as model defects until those checks pass.

## 4. Qualify reconstruction and replay

First build the bounded replay worker: new process, recorded task/layout/seed and settling sequence, recorded action prefix, then compare the source-inventoried fields, RNG and observations at the branch. Unknown hidden state remains a reason to fail qualification. Use at most 3 predeclared development states, 2 candidates/state and 3 identical-stream repeats. Freeze task-specific numeric tolerances before observing success; a reasonable initial same-machine target is 1e−10 maximum absolute difference for declared float64 physics/controller fields, exact counters/latches/RNG hashes, and exact integer RGB for the deterministic renderer. If a tolerance is inappropriate, diagnose and document the reason before a fresh rerun; do not loosen it to rescue candidate separation.

Preserve early success, missing nominal 32-step observations and setup-invalid attempts. Full 32-step realization and 16-step+fixed-continuation utility are separate arms. The complete result bank includes all candidates, while image-matched eligibility is reported separately. A fresh-process replay passing engineering tolerances is not a stochastic outcome estimate. Estimate stochastic opportunity later under a separately declared distribution of random streams.

## 5. Decide whether to collect the E1 bank

The unchanged direct policy must demonstrate competence on the fixed small development panel, and the joint path, reconstruction and rendering must be qualified. Then implement the artifact runner/collector against the existing ports and promote the draft candidate records into a versioned production schema. Expose legal predicted/realized evidence to scorer workers through separate exports; keep outcome labels/private states unmounted. Start with native/uniform selection and a true-outcome analysis reference before fitting the shared evaluator or direct history/action baseline. Do not run a confirmatory E1 comparison until split units, label budget, utility, meaningful effect and precision target are frozen.

Proposed engineering cap: two working days after machine access, tokenizer access and dependency/assets availability. Allow one diagnosed repair/retest per failed boundary. Infrastructure download time is recorded separately. If repeatable opportunity is absent, retain that result and reconsider the slice; do not search harder tasks until ranking appears useful. No new method claim is implied by completing these checks.
