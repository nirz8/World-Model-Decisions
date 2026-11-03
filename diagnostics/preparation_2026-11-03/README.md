# Non-GPU preparation evidence — 3 November 2026

Executed: local inference-file download/hash checks; whitelisted transfer and remote hash verification; original kitchen archive downloads and isolated local assembly; new CPU tests; Compose asset-override configuration validation; local detached CPU smoke. No checkpoint deserialization, container build/run, GPU computation or kitchen environment construction occurred in this stage.

- `remote-model-verification.json`: all four inference files match the pinned checksums on lab-5090.
- `local-kitchen-summary.json`: assembled file/tree identity and extraction counts; full index/overlay paths stay beside the ignored asset tree.
- `local-core-tests.log`: 17 tests (8 existing boundary + 6 job + 3 archive/tree checks) pass on the host. New tests include failed exec, literal arguments, duplicate IDs, timeout cleanup with a SIGTERM-ignoring child, missing Git, unsafe archive paths and file corruption.
- `local-detached-smoke.json`: successful bounded tmux CPU command. This alone does not establish remote SSH-disconnect survival.

Remote kitchen staging and remote detached checks are pending in this initial record. New host tests have not been rerun in a newly built CPU image because builds are currently deferred. Earlier 13 candidate-record checks remain preserved in their original diagnostic.

Kitchen hashes are observed snapshot identities of the original URLs, not upstream authenticated checksums. Current runtime qualification is still unqualified. See [operating guide](../../docs/PRE_GPU_PREPARATION.md).
