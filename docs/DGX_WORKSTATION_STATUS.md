# DGX workstation status — 4 November 2026

**Historical checkpoint:** later4 November DGX-first execution supersedes the allocation/next-step statements here. Full BF16 reference inference now runs on V100; native parity and scientific qualification remain open. Read [current state](../CURRENT_STATE.md), [minimum5090 plan](MINIMUM_5090_PLAN.md) and [new measurements](../diagnostics/dgx_limits_2026-11-04/README.md).

**Initial assessment completed:** [fit, decisions and next bounded step](DGX_WORKSTATION_ASSESSMENT.md), [executed diagnostics](../diagnostics/dgx_2026-11-04/README.md). Latest user authorization allows direct use of an idle GPU for short compatibility checks. This supersedes the earlier read-only-only DGX state; the 5090 still needs its separate GPU window.

| Item | Observed state |
|---|---|
| Account / host | nsassy, UID/GID 1005 / csms-dgx1 |
| Project | `/raid/users_data/nsassy/World-Model-Decisions` |
| Home | `/home/nsassy`; retained for SSH/configuration |
| GPUs | 8 × Tesla V100-SXM2-32GB; driver 580.178.04 |
| Availability | All eight idle, no compute jobs reported at 11:06 UTC after bounded checks; not a reservation |
| OS / RAM | Ubuntu 22.04.5, kernel 5.15.0-1110-nvidia; about 503 GiB RAM |
| Storage | Home on system disk (~188 GiB free), RAID separate (~2.99 TiB free); quota/backup policy unknown |
| Docker / Compose | Socket denied / Compose unavailable; restrictions preserved |
| Container route | SingularityCE 3.11.4-jammy; core and simulator SIF conversion/execution measured |
| CPU / GPU status | 30 CPU tests passed; V100 primitive rendering runs, exact RGB repeatability failed |
| Cosmos | Native V100 stack not supported by pinned optimized-library architecture lists; inference untested |

Fresh key-only login works without the old shared socket:

```bash
ssh -o ControlPath=none -o ControlMaster=no -o BatchMode=yes lab-dgx hostname
```

At the user's earlier explicit request, the existing research public key was appended to nsassy's authorized_keys and lab-dgx added to the local identity-selection block, preserving existing configuration. No private key was copied. Fresh public-key-only checks passed for all three hosts; key availability after local reboot remains unqualified. See [authentication evidence](../diagnostics/ssh_2026-11-04/key_auth_dgx.json) and [access guide](UNATTENDED_ACCESS.md).

Eight separate GPU memories do not constitute one process's usable memory. No Cosmos inference, kitchen rollout, scorer training or multi-GPU campaign ran. No system Docker permission, daemon, driver or Singularity configuration was changed. See the [predeclared qualification sequence](DGX_QUALIFICATION_PLAN.md) and [small final record](../diagnostics/dgx_2026-11-04/qualification-record.json); earlier [preflight](../diagnostics/dgx_2026-11-04/preflight.json) and [runtime discovery](../diagnostics/dgx_2026-11-04/container-access-update.json) remain historical snapshots.
