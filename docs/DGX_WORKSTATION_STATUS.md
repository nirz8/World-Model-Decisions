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

This is a promising additional resource, but Cosmos compatibility with these V100s remains untested. Preserve the selected 5090 foundation until an explicit compatibility assessment supports changing it. Eight separate GPU memory pools are not one process's available memory. The idle snapshot is not a reservation or authorization to start a workload.

The working connection uses:

```bash
ssh -S /tmp/wmd-lab-dgx-%C -o BatchMode=yes lab-dgx hostname
```

Fresh public-key-only login failed with both the alias defaults and the existing dedicated research identity explicitly selected. The current temporary master is therefore still required; its configured two-hour ControlPersist limit is an idle timeout. No authorized key or SSH configuration was changed. Permanent access can reuse the existing public research key after installation/configuration is requested; no new private key needs to be generated just because this is a new host.

No project, assets, containers or GPU workload were installed or started. Next resolve Docker access and Compose availability, assess the pinned model's V100 compatibility, and agree on allocation before runtime work. See the [measured preflight](../diagnostics/dgx_2026-11-04/preflight.json). Raw command observations were transcribed into that small structured record; no model-performance measurement is claimed.
