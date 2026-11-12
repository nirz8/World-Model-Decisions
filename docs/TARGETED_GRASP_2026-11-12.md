# Frozen mug/handle-targeted grasp diagnostic

The user explicitly requests grasping the mug or handle and checking whether
it fixes the missed grasps. Execute one bounded **privileged geometry-proposer
diagnostic**, not a learned/deployable policy or a prediction-quality claim.
Keep all earlier banks, thresholds and failed setup evidence.

## Before physical grasp trials

CPU-only inspect the18 installed mug XMLs with native MuJoCo3.2.6 compilation,
without creating/resetting an environment or executing physics steps. Transform
compiled collision vertices through geom poses; verify Panda finger-pad centres,
closing axis and their offset from grip_site. No assumed body/site quaternion
interchange: native legacy eef_quat is a body orientation, while pose control uses
the gripper site. Preserve per-asset resolved/unresolved geometry and raw clouds.
At most two≤300s CPU attempts permit ordinary pre-motion setup correction; no
behavior/parameter sweep. All geometry rules below freeze before grasp outcomes.

## Fixed actions and cases

Reuse starts218–221 at96, exact recorded prefixes and CoffeeSetupMug scene1/1.
Three plans ×two executions =at most24 simulator attempts. Base executes the
original32 commands, then64 zero-arm/last-gripper holds. Body and handle plans
each run96 commands at20Hz:

|Relative command indices|Fixed phase|
|---|---|
|0–11|Open, retreat10cm above initial hand pose, maintain initial site orientation|
|12–31|Align above the body/handle point with10cm clearance, orient jaws|
|32–51|Descend to the geometry-targeted grasp pose, hand open|
|52–67|Close while holding the grasp pose|
|68–87|Lift6cm with unchanged orientation and closed hand|
|88–95|Hold the lifted pose to inspect sustained contact/lift|

At the end of opening/retreat, capture the actual mug pose once and freeze the
target. Body centre uses a deterministic512-candidate XY circle fit, fixed seed
20261112,2mm inliers with coverage in at least9/12 angular bins, then least-squares
refinement. Using all height layers preserves sparse rim/base rings. The body
recipe pinches the rim wall opposite the handle,12mm below the rim capped at20%
of mug height, using the whole-cloud opposite radial support and a2mm inward
wall offset; it does not assume the entire mug
diameter fits between the fingers. The handle direction maximizes
opposite-side whole-cloud projection asymmetry over128 fixed azimuths; handle
bar vertices are selected at20–80% mug height.
Estimate body radius from its opposite half; use the median of handle vertices
beyond body radius+4mm and within12mm of the outermost bar. No case-specific
hand labels, chosen mesh IDs or post-outcome point edits. Unresolved geometry is
an unknown/invalid setup result, not a missed grasp or a replacement case.

Panda jaws close along the measured local pad axis. Aim that axis radially across
the rim wall for the body recipe or tangentially across the outer handle bar,
with tool fingers down the mug axis; choose the closer of the two
equivalent180-degree jaw orientations. Account for the measured grip-site/pad
offset. Commands use robot world pose and the **current** controller rotation;
translation error/0.05m and rotation-vector error/0.5rad, clipped to±0.8. Do not
change native controller gains, friction, object geometry or gripper force.
Record both target and actual site/pad geometry and before-command frames.

This proposer explicitly uses privileged mug pose and collision geometry. It
does not use success/outcome labels and is never represented as camera-only.
No object information is passed to a scorer; no model/scorer runs are allocated.
Execution0 records commands; execution1 replays that exact frozen array after
reset and the same96-prefix. It is a transport pair, not independent stochastic
success evidence. Stop at first native success; retain missing later endpoints.

## Measurements and frozen interpretation

Retain all four starts and all attempts. Reset/96 admissions preserve exact
nonimage/proprio, physics≤1e−10 and RGB max1/≤300 changed channels. Baseline128
transport is checked against the archived endpoint; all complete replay endpoints
use the same admission. No strict-image/native-parity upgrade is implied.

Report position and angular errors at alignment/descent/close/lift/hold. A
10mm/10-degree pre-close pose screen diagnoses targeting/execution; failure is
retained, without automatic retargeting or extra settling steps. Separately
report both-finger contact count over final8 commands, mug height change from96,
counter contact, and relative hand/mug geometry. Reuse the earlier grasp screen:
at least4/8 both-finger contacts and≥20mm mug lift. Always show its components;
false near20mm must not be described as “not holding.” A rescue requires both
complete exact-command repetitions to pass where baseline does not. Also report
the known-positive219 baseline, every candidate, unresolved/invalid measurements
and any early native completion. No outcome-driven state or trajectory selection.

This diagnoses short grasp feasibility only. Native600-action task success,
predicted/actual-future ranking and an attainable learned-predictor improvement
remain unmeasured. The96-command script is not the native32-command forecast
contract. A later full-task/horizon/scorer design needs a separate allocation.

## Criticism, limits and closure

The existing dedicated scientific critique applies; no new method is endorsed.
Even perfect geometry does not make a generic parallel-jaw pose an expert grasp:
wide bodies, handle accessibility, wrist limits and contact dynamics can defeat
it. Privileged targeting is a diagnostic control, not deployable competence.
Four known development states and deterministic repeated arrays do not establish
generalization. No grasp proxy replaces eventual task utility.

At most24 freshly idle locked GPU1 simulator attempts≤180s each/4320 job seconds;
CPU geometry≤2×300s; owned coordinator≤4800s; compressed references≤1GiB.
Excluded GPU0 unchanged. Installed isolated Singularity only. Zero Cosmos,
value/visual judges, training, weights/downloads, physical actuation or publishing.
No parameter tuning or failed-slot replacement. Preserve any setup failure;
ordinary implementation correction may continue only previously unrun slots
within these attempt/time bounds, with a pre-outcome amendment and unchanged
physical recipe. Stop on unrepairable integrity/resource/shared-machine faults.
Freeze source/input/prior-result hashes; independently audit commands, robot/mesh
frames, contacts, replay, all jobs and preserved data; inspect actual pictures,
save small evidence/report and synchronize project entrypoints. Raw runs stay
private. Close the allocation without automatically starting a full-task batch.

Primary support: installed pinned Robosuite Panda gripper XML and robot/controller
source; [MuJoCo3.2.6 mesh-frame documentation](https://mujoco.readthedocs.io/en/3.2.6/XMLreference.html#asset-mesh)
explains composition of compiled mesh offsets with geom poses. Read the relevant
mesh/geom discussion, not the entire reference; this is source guidance, not
an executed grasp result.

## CPU geometry correction before grasp trials

The first CPU job completed without physics or environment resets and resolved
16/18 target sets. A bottom-slice centre estimate was fragile for a low handle
and a sparse vertex layout. Preserve that report/source41941f1. Before any grasp
result, replace that estimate with the generic circle fit and whole-cloud
opposite radial support above, avoiding empty middle-height vertex slices. This
uses all18 saved geometry clouds, not task outcomes or manually chosen asset
targets. A regression covers sparse rim/base vertices and a low handle. The
second and last CPU compilation/check must report its own provenance; final
grasp source must use that same geometry implementation. Waypoints, gains,
contact/lift criteria, states and simulator attempt bounds stay unchanged.

## Completed allocation, 12 November 2026

All24 slots complete with no invalids, retries or replacements. Both targeted
recipes rescue218/220/221 under the unchanged contact/lift screen;219 remains
positive. Seven/eight first targeted trajectories pass the pre-close pose screen;
219 handle position error13.03mm is retained. All12 complete kinematic paths and
terminal images/state replay exactly. The two CPU geometry checks remain
preserved (16/18 then18/18 resolved before any physical results). All27 jobs
succeeded/terminal, selected GPU1idle. Native full-task utility and prediction
benefit remain unmeasured; no further execution is allocated. See the
[completed report](../diagnostics/targeted_grasp_2026-11-12/README.md) and frozen
[execution protocol snapshot](../diagnostics/targeted_grasp_2026-11-12/evidence/protocol.json).
Sourcef84a8c9 and its input/source/prior hashes remain authoritative for execution;
this completion note is post hoc and does not alter its frozen rules.
