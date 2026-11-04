# Reconnecting and running work while the user is away

Latest, 4 November 2026: at the user's explicit request, the existing research key was added to lab-dgx and the local identity-selection block extended. Fresh key-only logins pass for all three hosts, independently of old shared connections. No GPU allocation or Docker permission change follows from this authentication setup.

3 November 2026 update: the user completed the SSH-key setup. Fresh public-key-only connections from the agent execution environment now succeed to both lab hosts as nirsassy, with connection sharing disabled. This verifies reconnection without the previous password-opened masters in the current local session. No GPU work, scheduling or Docker permission change is implied. The agent performed verification and documentation only; the user made the authentication changes.

## Additional DGX host — 4 November 2026

`lab-dgx` now accepts fresh key-only logins as `nsassy`. Earlier failures were resolved after the user explicitly requested setup: the existing research public key was appended to the remote authorized_keys, and lab-dgx joined the local Host block selecting that identity. Existing keys and host/account mappings were preserved; remote .ssh/authorized_keys modes are 700/600 and local config is 600. The config backup remains outside this repository at `/home/nir-sassy/.ssh/config.before-lab-dgx-95392c4135`.

Reverified lab-dgx, lab-5090 and lab-amd with ControlPath=none, ControlMaster=no, BatchMode=yes and PreferredAuthentications=publickey; all exited 0. No temporary master or password entry was used in those tests. The private key was not copied or regenerated. See [verification](../diagnostics/ssh_2026-11-04/key_auth_dgx.json) and [DGX status](DGX_WORKSTATION_STATUS.md). Reboot/key-unlock lifetime remains untested.

## Successful verification after user setup

- lab-5090 returned hostname `csms-286712-sail` and user `nirsassy`.
- lab-amd returned hostname `amd-workstation` and user `nirsassy`.
- Both checks used `ControlPath=none`, `ControlMaster=no`, `BatchMode=yes`, `PreferredAuthentications=publickey` and an 8-second connection timeout; both exited 0.
- The first AMD tool attempt did not run because automatic approval review timed out; its single allowed retry succeeded. This was not an SSH failure.
- [Verification record](../diagnostics/ssh_2026-11-03/key_auth.json) preserves the exact command options and outputs. Key availability after reboot/logout and a future agent session remains untested.

## Recheck after reported inactivity logout

On 3 November 2026 the user reported an inactivity logout. Fresh key-only checks from the agent still succeeded for both lab-5090 (csms-286712-sail) and lab-amd (amd-workstation), each as nirsassy with exit status 0 and empty stderr. The checks disabled ControlMaster/ControlPath sharing and password prompts. No connection manually reopened by the user was needed for these checks. This establishes access after this reported event, not after a reboot or confirmed destruction of the local SSH agent; the exact session/logout mechanism was not inspected. No GPU work was started.

## Historical state before user setup

Both lab aliases resolve to nirsassy with public-key authentication enabled on the client. One existing lab-franka key is loaded in the local SSH agent, but fresh key-only logins to both lab-5090 and lab-amd failed. The checks explicitly disabled connection sharing and password prompts and ran only `true`. Thus existing password-authenticated masters remain the working route; a live master is not evidence that a new connection can authenticate. No private-key bytes were read or printed.

The two-hour ControlPersist value is an idle timeout, not an absolute connection lifetime. Increasing it can keep an existing session available longer, but cannot authenticate a new session after it is lost. [OpenSSH configuration](https://man.openbsd.org/ssh_config#ControlPersist).

## Setup instructions retained for reference

Create a dedicated Ed25519 key outside the repository, install only its public half in the user's account on each lab host, and configure the two aliases to select it. Prefer a passphrase-protected key loaded into the local SSH agent for the user's login session. The user unlocks it locally; the agent can then authenticate new SSH connections without asking for the server password. Availability ends if the key expires from the agent, the agent/session ends, or the computer restarts without another unlock. Local desktop keyring auto-unlock behavior has not been qualified.

One-time terminal commands for the user, if this setup is selected (do not overwrite an existing key at this path):

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_lab_research -C lab-research
ssh-add ~/.ssh/id_ed25519_lab_research
ssh-copy-id -i ~/.ssh/id_ed25519_lab_research.pub lab-5090
ssh-copy-id -i ~/.ssh/id_ed25519_lab_research.pub lab-amd
```

Enter the key passphrase and any server passwords only in the user's terminal. The currently authenticated masters could also install the public key without a new server password prompt once that change is requested. Installing a user's own authorized key normally does not require sudo, subject to lab/server policy. Never replace existing authorized_keys contents or reuse another project's private key by default.

Add the following matching block before broader matching defaults in `~/.ssh/config`, preserving the existing HostName/User mappings. Inspect existing identity settings before merging:

```sshconfig
Host lab-5090 lab-amd lab-dgx
    IdentityFile ~/.ssh/id_ed25519_lab_research
    IdentitiesOnly yes
    ForwardAgent no
    ServerAliveInterval 30
    ServerAliveCountMax 3
```

The first connection to a server must still use normal verified host-key trust. Do not disable host-key verification. Validate new authentication independently of existing masters:

```bash
ssh -o ControlPath=none -o ControlMaster=no -o BatchMode=yes -o PreferredAuthentications=publickey lab-5090 hostname
ssh -o ControlPath=none -o ControlMaster=no -o BatchMode=yes -o PreferredAuthentications=publickey lab-amd hostname
```

The user reported completing these setup instructions; the agent independently executed the fresh-login checks successfully. Do not regenerate or overwrite the working key merely to follow this guide again. [OpenSSH key generation](https://man.openbsd.org/ssh-keygen) and [authorized-key format](https://man.openbsd.org/sshd#AUTHORIZED_KEYS_FILE_FORMAT) are the primary references.

## If unattended access must survive client reboots

A cached encrypted key alone does not guarantee this. An always-on runner needs a deliberately configured noninteractive credential source. A separate key without a passphrase is one option, if acceptable under lab policy: its private file becomes directly usable login authority. Protect it outside Git, use normal owner-only file permissions, and register it only on the required accounts. Server-side `restrict` can disable forwarding and PTYs; it does not restrict arbitrary shell commands or confine the key to the project directory. A forced-command job launcher can narrow permissions further but needs its own design and will not support arbitrary interactive engineering. No such credential or launcher was created here.

## Authentication, job persistence and agent availability are separate

- Authentication enables a fresh SSH connection. It does not allocate the GPU, grant Docker access or bypass tool approval rules.
- A long remote command should be launched as a named detached tmux job or a batch-scheduler job, with logs, exit status and a declared time/resource budget. Such a job can continue after the SSH connection drops. A bounded host-process wrapper is now implemented as `scripts/run_job.py`; see [preparation evidence and limits](PRE_GPU_PREPARATION.md). Both local and remote CPU persistence checks passed, including reconnecting after the remote launch SSH exited; see the per-host record. Docker-container timeout cleanup and reboot survival are not qualified.
- For the current local execution arrangement, keep the computer/agent runtime online and able to reach the lab, including any needed VPN. If using phone Remote to steer the desktop, official guidance requires the connected computer to stay awake, online and signed in. [Official Remote instructions](https://developers.openai.com/training/walkthroughs/working-on-your-phone). Phone pairing and local sleep behavior were not inspected or changed.
- Remote job survival is not continued reasoning by an unavailable agent. Fully independent work while the local computer is off requires an always-on execution environment with its own configured agent/authentication; that is separate work.

When the user later resumes the bounded qualification stage, confirm ordinary Docker access and the agreed GPU window, verify key-only login, and use a bounded persistent job. Current file-preparation-only and wait-for-a-free-window instructions remain active. Do not create polling loops or scheduled runs merely because this guide exists.

## Reading depth

OpenSSH ControlPersist and authorized_keys options plus key-generation introduction were read. Official OpenAI Remote setup requirements were read; no guarantee about this installed client's unattended lifetime, approval behavior or account limits was inferred. Local effective SSH settings, public-key fingerprint, agent identity listing and two fresh read-only authentication attempts were inspected. No secret material is included here.
