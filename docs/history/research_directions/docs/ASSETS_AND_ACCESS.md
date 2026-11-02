# Reusable assets and historical access state

## Read-only refresh for prediction and decision experiments

On 2 November 2026, inspected PandaSim AGENTS, README, current research state, evaluation quickstart and persistent-evaluation documentation for the [experiment program](../../../../literature/PREDICTION_DECISION_EXPERIMENTS_2026-11-02.md). Existing policy/evaluation/action-trace infrastructure is relevant, but a compatible action-conditioned WAM and matched predicted/realized branch bank are not established assets in this inspection. Documented scene restoration checks geometry and zeroes object velocities; the reported matched evaluations are not bit-identical full-state or RGB restores. Arbitrary mid-episode branching remains unqualified. No stack, sidecar, model, GPU or hardware session was started and no source-project file changed. Historical closed studies remain closed.

Original handoff recorded 29 October 2026; Panda lab context added 31 October 2026. **No live remote or GPU check was performed in this discovery workspace.**

## Panda lab and software context imported on 31 October 2026

**User-confirmed:** the lab robot is a **Franka Emika Panda**, and **no real-robot experiment has been performed yet**. The user identified `/home/nir-sassy/SAIL/PandaSim` as the source of existing integration work. That checkout calls itself PandaVLA. It was inspected read-only; no simulator, model, ROS stack or hardware connection was started.

The source [README](/home/nir-sassy/SAIL/PandaSim/README.md) and [architecture](/home/nir-sassy/SAIL/PandaSim/docs/architecture.md) describe a simulation research stack with a replaceable robot backend. They explicitly describe real hardware as a future backend. This establishes substantial reusable software, but does not document a qualified physical Panda driver or installed lab sensors in the inspected checkout.

### Available software interfaces

| Component | Documented or inspected capability | Research implication |
|---|---|---|
| Platform | ROS 2 Jazzy; Dockerized Isaac Sim preferred; Gazebo Harmonic fallback | Existing Panda simulation infrastructure can reduce setup work. Neither simulator was launched here. |
| Planning and execution | Named/joint/Cartesian planning behind `planner/plan_motion`, MoveIt/cuMotion paths, `panda_robot_api` trajectory execution and gripper service | Suitable starting point for planner-mediated manipulation. This is not a qualified direct-torque or high-rate Cartesian hardware loop. |
| Current action contract | V5 predicts four rows of local TCP translation, yaw and a latched gripper event | Current policy outputs have four motion coordinates; roll/pitch are observed, not predicted. General six-DOF manipulation would need an explicit contract change. |
| Observations | Simulated front, wrist/local and side RGB views; V5 wrist/local profile plus 32D joint, gripper, TCP and previous-action/state history | Camera models, mounts and calibration on the physical robot remain unrecorded here. Object poses are teacher/evaluation metadata, not policy input. |
| Recorder and evaluation | Source-stamped asynchronous 5 Hz recording; genuine command-boundary policy queries; serial fixed-checkpoint evaluation; replay and causal traces | Reusable tools for distinguishing policy decisions, planned/realized motion and task outcomes. The 5 Hz recorder is not a hardware control-rate claim. |
| Contact telemetry | Native PhysX contacts and runtime monitoring in simulation | Does not establish physical force/torque or tactile sensing. |

Interface sources: [module contracts](/home/nir-sassy/SAIL/PandaSim/docs/module_contracts.md), [V5 contract](../../../pandasim_context/smolvla_v5_local_interaction_contract.md), [robot API](/home/nir-sassy/SAIL/PandaSim/src/panda_robot_api/panda_robot_api/robot_api_node.py), [controller configuration](/home/nir-sassy/SAIL/PandaSim/src/panda_controllers/config/panda_arm_controllers.yaml). The inspected controller configuration uses position commands and position/velocity state interfaces; its 250 Hz configured update rate is not a measured real-robot rate. `ExecuteGripper.srv` accepts a finger-position target; do not silently reinterpret this as a qualified hardware force command.

### Completed simulation work

The [authoritative source state](../../../pandasim_context/current_research_state.md), dated 11 October 2026, records actual historical policy training and simulator rollouts. These are separate from the old VLA-Rule-Transfer project, which has no policy results. The following are documented results, not fresh reproductions or a raw-artifact audit:

- **End-to-end capability:** teacher collection, dataset export, SmolVLA adaptation, planner-mediated policy execution and instrumented evaluation have been exercised. The Ready-to-pick-and-place extension completed 200 episodes, split 160/16/24. A clean 40K-update continuation reached 10/12 Ready and 7/8 near-contact successes against parent 0/12 and 7/8 on the same reopened panel. This is repeated-panel evidence, not a sealed independent test or hardware result.
- **Runtime comparisons:** a fresh 192-trial near-contact panel compared e3, e4 and e4 with one opening event suppressed across two checkpoints. The e4 completion gain was supported for one checkpoint, not both; the event-specific explanation remained inconclusive. Earlier 92/96 results belong to a different panel and must not be pooled with these.
- **Latest completed study:** 256 slots compared original versus modified cross-query motion labels under e3/e4 execution. Ready e4 totals were 32/48 for each label arm; the paired difference was zero points with a 95% interval of −14.58 to +14.58. Modified labels did not improve aggregate e4 outcomes. Five setup-invalid attempts were preserved; no identity exhausted. The program is closed.

Sources: [Ready extension](/home/nir-sassy/SAIL/PandaSim/docs/v5_ready_full_task_extension_plan.md), [runtime panel](/home/nir-sassy/SAIL/PandaSim/docs/v5_paper_runtime_evidence.md), [latest study closure](/home/nir-sassy/SAIL/PandaSim/docs/v5_motion_only_study_closure.md), with the current-state page taking precedence over older skill summaries. No global runtime or physical-robot deployment was promoted by these results.

**Still unresolved for physical validation:** installed cameras and calibration; available physical driver/control modes; force/torque/tactile access; measured feedback/command rates; physical resets and operator availability. The Panda model is now known. These remaining capabilities must be established only when a candidate needs them. Existing simulation achievements reduce engineering uncertainty; they do not settle novelty or authorize restarting the closed PandaVLA studies.

## Original project, preserved

Location: [/home/nir-sassy/SAIL/VLA-Rule-Transfer](/home/nir-sassy/SAIL/VLA-Rule-Transfer).

Useful originals: [research brief](/home/nir-sassy/SAIL/VLA-Rule-Transfer/RESEARCH_BRIEF.md), [asset audit](/home/nir-sassy/SAIL/VLA-Rule-Transfer/ASSET_AUDIT.md), [measured qualification](/home/nir-sassy/SAIL/VLA-Rule-Transfer/SCREEN_STATUS.md), [runbook](/home/nir-sassy/SAIL/VLA-Rule-Transfer/RUNNING.md), [remote notes](/home/nir-sassy/SAIL/VLA-Rule-Transfer/REMOTE_STATUS.md).

Reusable components include an actual-step trajectory recorder, simulator transition traces, restoration/warmup equality checks, expert replay, common-eligible-population selection, object-aware carrying-height scoring, loader-tuple inspection, π0.5 LoRA preparation, and prepared height-servo/CAG adapters. These are assets to consider after selecting a question, not a reason to choose that question.

## Recorded measurements from VLA Rule Transfer

- Six actual expert trajectories on three LIBERO-PeRM tasks, one reset per task/behavior pair; 1,203 actions replayed exactly. Fifteen CPU checks passed in the historical qualification.
- First-decision state/RGB/proprioception equality was obtained after repairing restoration and warmup asymmetries.
- The old locally qualified common reset pool had one reset/task. A fixed 600-attempt remote CPU preparation bank was launched, preserving failures. Its completion and later metric-freeze outcome are **unknown here**.
- A public π0.5 checkpoint download completed: 12,439,085,481 bytes, 16 files hashed, 152.36 seconds recorded download time.
- Twelve actual simulator frames passed export/readback and CPU normalization. No optimizer update or model inference was performed by that check.
- For this old transfer study: recorded GPU policy runs and VLA model rollouts are zero; measured policy peak VRAM is unavailable. This does not describe the separate PandaSim experiments above. No new algorithm performance was measured for the transfer study.

The source reports contain individual trajectory heights/timings and retained failure records. Those are expert-pipeline checks, not VLA success rates or evidence for the current research candidates.

## Compute and connection history

| Resource | Historical information | Current implication |
|---|---|---|
| Local workstation | Local 8 GB GPU/driver route was unsuitable; CPU simulator work succeeded | Do not use this capacity to choose a weak research model. |
| RTX 5090 | SSH alias `lab-5090`; VPN required. A key was rejected; the user established password-authenticated SSH multiplexing. | Connection/session must be revalidated when needed. No credentials or SSH config copied here. |
| 5090 availability | Initial snapshot: 28,173/32,607 MiB occupied and 96% utilization by existing jobs. The last reported job ownership was `amintz`; a later current check could not authenticate. | Historical occupancy/ownership only. User requested GPU testing wait; no existing job was stopped. |
| Remote isolated project | `/home/nirsassy/VLA-Rule-Transfer-screen` on the 5090 workstation | Existing remote assets stay there. Migration did not contact the host or change jobs. |
| DGX | 8×V100-32 GB available in principle; no alias/address configured in the recorded conversation | Access and workload compatibility remain unqualified. Do not assume pooled VRAM or measured throughput. |

Old remote notes recorded a CPU preparation process with PID 4073140 and a status file `runs/prepared_screen/status.json`. Those are historical identifiers, not evidence that the process still runs or that the work finished. Do not poll or resume it merely as part of research discovery.

The old study's 20–100 GPU-hour pilot allowance was an unmeasured planning range for its particular recipe. It is **not** an estimate for a new direction. Measure acceptance, peak VRAM and timing after selecting a method and qualifying hardware.

## Hardware validation

The lab robot is the user-confirmed Franka Emika Panda described above. No real-robot experiment has been performed. Its physical sensing, control and timing capabilities remain unqualified by this handoff; simulation contracts are not physical-interface certification.
