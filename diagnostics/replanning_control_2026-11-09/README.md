# Cached-tail versus fresh replanning control

Authorized9 November2026; [frozen protocol](../../docs/REPLANNING_CONTROL_2026-11-09.md). Implementation passes52 CPU tests, including source/offset/stale-input/budget contracts and independent verification of actual commands against full immutable32-row candidate arrays. A synthetic corruption of both receipt and trace is rejected by the independent array check.

Execution uses new run`outputs/replanning_control_2026-11-09/replan-01` and coordinator`replanning-control-20261109-01`, at most24 branches/384 model queries/10800s. The read-only local follower`replanning-follow-20261109-01` will audit terminal workers, transfer identity-checked legal bundles and small traces, and check actual commands against source arrays. Large private state snapshots stay on DGX; the model never receives them. No new visual ratings are requested for these different-horizon predictions.

Status before launch: frozen source verification pending. No result is measured yet. Preserve the completed source bank and use the new exclusive IDs only once.
