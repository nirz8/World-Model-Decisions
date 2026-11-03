# Preparation while Docker and a GPU window are pending

3 November 2026. The user asked what could be prepared with roughly 15–16 GB free on the 5090. Proceed with file provisioning, CPU checks and job tooling. Container builds/runs and GPU workloads remain deferred. A fresh read-only snapshot reported 16,743 MiB free out of 32,607 MiB and 92% utilization; free memory is neither a compute allocation nor a peak-memory measurement for our joint-generation path.

## Assets and provenance

The four inference files (policy, statistics, cached instruction embeddings and video tokenizer) total 4,884,229,034 bytes. They were downloaded locally using the granted Hugging Face account, verified against the pinned SHA256 values, copied as a four-file whitelist, and verified again on lab-5090. No Hugging Face credentials or cache metadata were transferred. No checkpoint or pickle was deserialized.

The original four kitchen archives from the pinned RoboCasa fork total 3,719,651,425 bytes. Their original Box URLs work for actual GET requests despite returning 404 for metadata-only HEAD requests. The newer official Hugging Face archive set has different sizes and hashes; it was not substituted. `configs/kitchen-assets.lock.json` records the original URLs and locally observed SHA256 pins. These are reproducible snapshot identities, not publisher-authenticated checksums. The optional AI-generated object pack remains omitted, matching the pinned downloader defaults.

The provisioner uses only the Python standard library. It verifies archives before extraction, rejects unsafe paths and links, skips macOS archive metadata, records overwritten source files, and assembles an isolated asset tree using the clean pinned source checkout. The source XML overlay order follows the original downloader. Local output has 34,675 files / 8,458,643,680 bytes, with tree digest `e415f62596f14291ec8b08a04f49a3ed3fe867a294fdcbcb2ee3dad2c0db06f3`. A separate full-tree verification also passed locally. The full per-file index and extraction details remain beside the ignored assets.

Remote kitchen provisioning and a separate full-tree verification also passed. The local and 5090 trees have identical lock/tree digests, file counts and byte totals. The download/assembly job completed after the launch SSH connection had closed. See the dated diagnostic for per-host evidence.

From the project root, provisioning is explicit and repeatable:

```bash
python3 scripts/provision_kitchen_assets.py                 # plan only
python3 scripts/provision_kitchen_assets.py --download --assemble
python3 scripts/provision_kitchen_assets.py --verify
docker compose -f compose.yaml -f compose.assets.yaml --profile sim config --quiet
```

Reserve about 13 GB for the kitchen archives, assembled tree and source files, in addition to model files and future images/runs. Archives are retained for provenance/reconstruction. Existing prepared assets are reverified, not silently replaced. After an interrupted assembly, inspect and remove only the abandoned `.assemble.lock` and its owned `.prepared-*` staging directory before retrying; do not remove another active job's files.

`compose.assets.yaml` mounts `data/robocasa/prepared/assets` read-only at the source package's expected asset path. Missing host assets cause an error. Include both Compose files for kitchen runs. Configuration parsing alone does not establish that an environment loads every referenced asset or that EGL works.

## Bounded jobs and SSH disconnects

`scripts/run_job.py` runs an explicit argument vector without shell interpretation and creates a unique directory under `outputs/jobs/`. It records the command, working directory, available Git identity, timeout, separate logs and final exit status. Reusing a job ID fails rather than overwriting results. Use unique IDs and keep credentials out of command arguments.

```bash
python3 scripts/run_job.py --job-id cpu-check-001 --timeout-seconds 60 --detach -- \
  python3 -B -m unittest discover -s diagnostics/candidate_contract -p 'test_*.py' -v
cat outputs/jobs/cpu-check-001/result.json
```

Detached mode uses a dedicated `tmux -L wmd` server and named session. A successful launch is not a successful job: inspect `result.json` and logs. Missing, incomplete or malformed results are unknown, never inferred success. There is no scheduler, GPU polling loop or automatic experiment resumption.

Local and remote detached CPU checks passed. The remote launch SSH connection closed before a separate fresh, non-multiplexed connection retrieved the successful result: 17 core tests, 13 candidate-record tests and Compose configuration validation. This tests SSH-disconnect survival, not host reboot or every server logout policy.

Timeout/interruption cleanup covers foreground processes in the owned process group, including children that ignore SIGTERM. It does not control daemon-owned Docker containers or children that deliberately detach into another session. Do not use this as a qualified Docker experiment timeout yet: the next runtime stage needs named-container cleanup and a measured timeout/interrupt check. Hard termination of the worker or host loss can leave an incomplete record.

## Remaining qualification

1. After the user resolves Docker access, build the frozen model image and record dependency/image identities. Host CPU tests do not qualify the image.
2. Once a GPU window is agreed, verify actual Blackwell kernels and run one serial joint action/future/value sample, recording peak VRAM. Roughly 16 GB free is encouraging but not a measured capacity guarantee.
3. Load the fixed kitchen and qualify camera processing, controller/action semantics, teardown/recreation and prefix reconstruction before collecting candidates.
4. Complete the collector/scorer transport and freeze the first E1 comparison. File checks do not demonstrate model quality, rendering integrity or selection headroom.

No policy training, GPU experiment, kitchen rollout, PandaSim migration, hardware actuation or research outcome is part of this preparation. See [runtime sequence](NEXT_RUNTIME_STAGE.md), [architecture](ARCHITECTURE.md), and [preparation evidence](../diagnostics/preparation_2026-11-03/README.md).
