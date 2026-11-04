# RTX5090 remote preparation

**4 November update:** the user configured group access and supplied successful output from `ssh -o ControlPath=none -o ControlMaster=no lab-5090 'docker ps'`. The empty table verifies Docker daemon access without sudo; it says nothing about non-container GPU jobs or GPU kernel compatibility. The earlier denial below is historical. AMD setup remains deferred by the user. No agent permission changes or container/GPU runs followed this report.

Checked 3 November 2026 after the user opened the SSH master. The reusable connection works; no password was supplied to or handled by the agent.

| Item | Observed state |
|---|---|
| SSH target/account | lab-5090 / nirsassy |
| Dedicated project | /home/nirsassy/SAIL/World-Model-Decisions |
| Creation | Local committed snapshot 7db8d9340252583f333fadd0b054613ec7299d14 transferred as a Git bundle and cloned; no remote configured |
| GPU | NVIDIA GeForce RTX 5090, 32607 MiB, SM12.0, driver 595.91.07 |
| Current use | Four compute jobs; 11651 MiB free;95–96% utilization during checks |
| Disk | More than 3 TB available on the project filesystem |
| Account | UID/GID 1006; groups nirsassy,users |
| Docker | Client 29.7.2 and Compose 5.5.0 installed; daemon socket access denied |
| Privilege check | Existing sudo path denied; no permissions, groups, daemon or jobs changed |
| Host CPU tests | 8 core + 13 record tests passed under Python 3.14.4 |
| Compose | Client-only config validation passed; ignored .env sets UID/GID 1006 and device 0 |

The exact read-only [preflight report](../diagnostics/remote_2026-11-03/preflight.json) is preserved. Observed utilization and memory are a point-in-time snapshot, not a reservation or promise of availability. No remote CUDA/model/simulator container job has been started. Docker builds are not possible under the current account permissions. Rootless Docker is not configured; we have not attempted a new privilege mechanism or changed system setup.

All three upstream repositories are fetched, clean and exactly match their pinned commits. The original local checkouts and previous lab projects remain untouched. No model or kitchen assets were downloaded and no credentials were copied. The project snapshot includes source, research documentation and small qualification artifacts only.

## Required next conditions

The user completed the [SSH-key setup](UNATTENDED_ACCESS.md). Fresh public-key-only connections from the agent now succeed to both lab hosts with master sharing disabled. The old password-opened masters are optional; prefer `ssh -o BatchMode=yes lab-5090 ...`. This verification applies to the current local key/agent session, not to unattended access after a reboot. Docker/resource prerequisites remain unchanged.

The user answered on 3 November: **prepare files only for now; wait for a free GPU window**. Runtime work is deferred; do not start concurrent GPU checks or change account permissions. Docker access and a free window must both be available before resuming qualification. The 11.4 GiB free snapshot is not a validated joint-inference memory budget. Never stop or change existing jobs as a workaround.

A subsequent read-only owner check at 12:33 UTC on 3 November found all four Python GPU jobs owned by `amintz`: PIDs 1332873, 1334672, 3892056 and 374783, approximately 5 GiB each. This is a dated observation, not a current availability guarantee.

After access changes, check `docker version`, `id -nG` and current GPU use again. A fresh SSH login/control connection may be needed for changed group membership. The reusable master command remains:

```bash
ssh -M -S /tmp/wmd-lab-5090-%C -o ControlPersist=2h -fnN lab-5090
```

When the connection exists, agent commands use `ssh -S /tmp/wmd-lab-5090-%C -o BatchMode=yes lab-5090 ...`. Do not request the password in chat or disable host-key verification. Keep account access and credentials out of source control. Follow [NEXT_RUNTIME_STAGE.md](NEXT_RUNTIME_STAGE.md) once the permission/resource prerequisites are met. Tokenizer access is verified locally; target-machine access or credential-free transfer of already verified artifact bytes is still to be arranged. Do not copy a local authentication token into the project or image.
