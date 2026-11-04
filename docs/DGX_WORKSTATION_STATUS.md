# DGX read-only status — 4 November 2026

The user supplied `lab-dgx` and opened the shared SSH connection. Connection succeeds as **nsassy**, UID/GID 1005, on `csms-dgx1`. This account name differs from **nirsassy** on the other workstations; do not copy their account paths or UID/GID settings blindly.

| Item | Observed state |
|---|---|
| GPUs | 8 × Tesla V100-SXM2-32GB |
| Availability snapshot | All eight at 0% utilization, each with 32,495 / 32,768 MiB free; no compute processes reported |
| NVIDIA driver | 580.178.04 |
| OS | Ubuntu 22.04.5 LTS, kernel 5.15.0-1110-nvidia |
| Host memory | About 503 GiB total, 497 GiB available |
| Home filesystem | About 189 GiB available |
| Docker | Client 27.5.1 installed; daemon socket access denied |
| Compose | `docker compose` unavailable |
| Host tools | Python3, Git, rsync and tmux present |
| Additional container runtime | `/usr/bin/singularity`: `singularity-ce version 3.11.4-jammy` |

This is a promising additional resource, but Cosmos compatibility with these V100s remains untested. Preserve the selected 5090 foundation until an explicit compatibility assessment supports changing it. Eight separate GPU memory pools are not one process's available memory. The idle snapshot is not a reservation or authorization to start a workload.

The working connection uses:

```bash
ssh -S /tmp/wmd-lab-dgx-%C -o BatchMode=yes lab-dgx hostname
```

Fresh public-key-only login failed with both the alias defaults and the existing dedicated research identity explicitly selected. The current temporary master is therefore still required; its configured two-hour ControlPersist limit is an idle timeout. No authorized key or SSH configuration was changed. Permanent access can reuse the existing public research key after installation/configuration is requested; no new private key needs to be generated just because this is a new host.

No project, assets, containers or GPU workload were installed or started. Next confirm the lab-supported use of the installed Singularity runtime, assess the pinned model's V100 compatibility, and agree on allocation before runtime work. Docker-group access is not required merely to retain a containerized project. See the [measured preflight](../diagnostics/dgx_2026-11-04/preflight.json). Raw command observations were transcribed into that small structured record; no model-performance measurement is claimed.

## Container route after the user's permission concern

The user clarified that DGX Docker restrictions may be intentional. Read-only command lookup found Singularity, Docker, nvidia-container-cli, newuidmap and newgidmap. Apptainer, Podman, Slurm commands and the Docker rootless setup script were not found on this noninteractive PATH; this does not prove their system-wide absence. Only version/path commands were run; no container was pulled or launched.

Primary evidence: the [SingularityCE 3.11 Docker/OCI guide](https://docs.sylabs.io/guides/3.11/user-guide/singularity_and_docker.html) establishes import/conversion of Docker images into its native SIF format, and the [3.11 GPU guide](https://docs.sylabs.io/guides/3.11/user-guide/gpu.html) documents NVIDIA support via `--nv`, subject to driver/library/device compatibility. Read depth: Docker/OCI overview and conversion workflow; GPU option behavior and requirements. Checked 4 November 2026. Current Docker rootless documentation was also inspected; its prerequisite configuration is unverified and no second daemon is proposed here.

Inference/conditional plan: retain our Dockerfiles, build images on the 5090, export/convert an exact image into SIF, and run the batch workers through a small Singularity launcher. Compose commands would be translated into explicit worker invocations, bind mounts and environment settings. Qualify image provenance, legal/private data separation, GPU selection, rendering and cleanup for that launcher. The Python interfaces and experimental records can stay the same. This is a plan, not an executed migration or a guarantee that every image works unchanged.

Confirm the lab's supported usage/allocation procedure before runtime work. The installation alone does not establish policy, and container compatibility does not resolve Cosmos's separate V100 kernel/dtype constraints. Do not change system Docker permissions or configure a new daemon to route around the restriction.
