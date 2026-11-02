# Conditional PandaSim capability reuse

**Decision: migrate no PandaSim runtime code now.** The first world-model experiment uses the pretrained model's native simulator. PandaSim stays intact as a potential later validation backend. Developing this small harness is preferable to rebuilding its ROS/robot infrastructure or forcing an unadapted WAM into its V5 interface.

## Context actually available

Read-only source checkout: `/home/nir-sassy/SAIL/PandaSim`, HEAD 4caeb3dd9ef73b1b505d5113cc6469ab51dbe0a0. File-level hashes are in [IMPORT_MANIFEST.json](IMPORT_MANIFEST.json); no clean-tree claim is inferred from HEAD. [Current-state snapshot](pandasim_context/current_research_state.md) supersedes the installed skill's older experiment examples.

PandaSim documents ROS 2 Jazzy with Isaac as the preferred backend and Gazebo compatibility. VLA commands pass through task manager, planner and robot API. Its V5 interface uses wrist/local RGB + state32 and h4 × 5 local motion/yaw/gripper-event rows; label semantics and executed horizons differ by checkpoint. It has frozen-policy evaluation, independent timed outcome monitoring, source-stamped observations, inference seed attestations and recorded invalid-attempt handling.

Persistent evaluation restores scene geometry, zeroes object velocities, verifies fresh measured poses and runs serially with a fixed checkpoint. Documented RGB and trajectories are not byte-identical between restores. This is not an arbitrary mid-episode branch snapshot. No live capability was retested during this handoff. Physical Panda sensors, driver modes and timing remain unqualified, and the user reported no completed real-robot experiment.

## Reuse map

| Capability | Source reference | What to reuse now | Later migration trigger and acceptance |
|---|---|---|---|
| Versioned observation/action/execution contract | `docs/smolvla_v5_local_interaction_contract.md`, `src/panda_vla_smolvla/panda_vla_smolvla/contract.py` | Design principle and documented semantics only | A Panda-compatible model/backend is selected; prove units, frames, timestamps, gripper semantics and realized commands |
| Trial identities, immutable config and resume evidence | `scripts/eval/persistent_isaac_session.py`, evaluation docs | Manifest concepts in a simulator-independent schema | Port only a useful standalone helper after dependency inspection; test reject-on-mismatch and interrupted-run behavior |
| Timed physical outcome monitor | `scripts/deploy/timed_full_task_outcome.py`, qualification docs | Distinguish physical completion from executor warnings | A concrete Panda task needs it; qualify simulation-clock/source stamps and missing-data handling |
| Paired branch execution | Persistent-evaluation docs and restored-boundary panel | Record that it is not yet available | A Panda counterfactual study needs it; implement/prove full restore including joints, velocities, controllers, latch, cache, RNGs and time |
| ROS task manager, planner, robot API, Isaac wrappers | Existing PandaSim architecture | None | Later hardware-facing validation; use a versioned adapter and preserve source defaults, rather than copy the whole repository |
| Existing SmolVLA weights and datasets | Source metadata/evidence | Context only | A compatible Panda experiment explicitly uses them; immutable references, provenance and licensing before copying |

Paths identify candidate source locations; implementation internals were not exhaustively audited. Most current value is procedural knowledge, not portable code.

## Migration sequence if justified

1. Specify the later Panda task and why the native simulator cannot answer it. Confirm real cameras, control interface and timing before making them method requirements.
2. Define the new project's backend interface independently of ROS messages. Keep proposed actions, actual commands, contact evidence and task utility separate.
3. Add a thin PandaSim adapter against a pinned source revision. Do not change existing checkpoints, datasets or historical reports. Extract a utility only if it is both needed and separable; record its origin and license.
4. Qualify the exact changed boundary in simulation: observation freshness, action realization, outcome timing, restoration/repetition and source cleanup. Do not infer equivalence from identical seeds or scene names.
5. Consider hardware only after a model compatible with the physical observation/action contract exists and the user has authorized that stage.

No migration, service launch, policy training or hardware action was performed. The source project's closed motion-only and runtime studies remain closed.
