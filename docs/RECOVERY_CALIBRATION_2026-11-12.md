# Frozen short recovery calibration

**Completed and audited,12 November2026:** [Report](../diagnostics/recovery_calibration_2026-11-12/README.md).23 valid completed slots and one preserved setup failure; no invalid-slot retry. Eleven exact path pairs; no missed-grasp rescue. Zero model calls and full-task trials; both full-task recommendation gates remain false. All26 jobs terminal and GPU1idle. Allocation closed; no additional execution or automatic retry. Frozen methods and pre-recovery amendment below remain preserved; this status annotation was added after source0044cfa.

The user said “Run it” for the recommendation to calibrate a substantially
different recovery movement in short replays before another full experiment.
This authorizes the finite calibration below, not another full-task or model
comparison. Preserve every completed bank and failed idea.

## Fixed design before execution

Use the same four development starts218–221, exact96-command prefixes and native
CoffeeSetupMug scene1/1 simulator. Three recipes, two executions each:24 bounded
simulator jobs. Base holds the original32-command proposal followed by32 zero-arm
commands with its last gripper command. Recovery± each use64 commands:

|Indices, zero based|Robot-relative target|Gripper|
|---|---|---|
|0–3|Decision end-effector position|Open|
|4–15|4cm above decision position|Open|
|16–27|4cm above and4cm to ±controller lateral axis|Open|
|28–43|Return diagonally to decision position|Open|
|44–51|Hold decision position|Close|
|52–63|4cm above decision position|Close|

Use legal observed end-effector world position and the robot controller's fixed
base rotation. Translation command is base-frame target error divided by0.05m,
clipped to±0.8; rotation commands0. Do not change gains, controller, base,
camera, source or physics. Robot-frame conversion uses robot kinematics only.
No object poses/contact/success/images enter command construction. Object truth
is recorded separately for post-command diagnostics. The initial approach point
may be unsuitable for grasping; this is a feasibility test, not an expert policy.

Execution0 records its64 actual commands. Execution1 resets/replays the same96
prefix and those exact64 commands open loop, rather than recalculating feedback.
Baseline also uses this recording/replay path. All recipes use explicit physical
arrays; no raw-versus-retiled model comparison is made or qualified here.
This64-command horizon is not the previous32-command forecast contract.

Record legal observations at reset,96 and phase boundaries, including128/160;
compressed state at reset/96/128/terminal; every command,20Hz timestamp and task
diagnostic. Stop at first native success and retain any missing later endpoint.
A native false at160 is **not** a full-task failure. No policy continuation runs.

## Frozen interpretation

Audit reset/96 state against the saved reference before interpretation, using
unchanged physics1e−10/nonimage exact and RGB max1/≤300 changed-channel allowance.
Audit replay endpoints under that same allowance; retain strict equality status.

For each first recovery, measure actual retreat at16 relative commands≥30mm,
signed lateral movement at28≥25mm, return error at44≤10mm and lift at64≥25mm.
Report each condition for every start/route; failed motion/grasp checks do not
trigger amplitude/gain/waypoint tuning or replacement cases. All24 slots run
unless an integrity, numerical, resource or shared-machine failure stops them.

Grasp feasibility is a separate simulator diagnostic: at least4 of the final8
commands have both-finger contact, and terminal mug height is≥20mm above96.
It is not a new utility or a substitute for eventual native task success.
Report whether the positive219 baseline satisfies this screen and whether any
previously missed baseline is rescued. Only recommend a separately frozen
full-task comparison if motion/replay are usable and a recovery creates such
a development grasp opportunity. At least one fixed side route must pass all
four motion checks at all four origins, with an admitted repeat and at least
one held/lift rescue where the baseline proxy is false; baseline219 must pass
the positive held/lift screen. No full-task success or prediction benefit is
inferred from this calibration. If no opportunity appears, recommend reassessing
grasp targeting rather than scaling the same batch.

## Criticism, bounds and closure

The existing dedicated scientific critique remains applicable; no novel method
is endorsed. Four inspected development states and robot-relative waypoints can
produce artificial/off-policy behavior. Returning to the original robot pose
does not locate the mug. Two exact executions establish transport repeatability,
not stochastic robustness; a grasp proxy does not establish completed utility.
These objections motivate this short calibration before more expensive runs.

At most24 simulator jobs,≤180s each/4320 simulator-GPU job seconds; owned
coordinator≤4500s, compressed references≤1GiB. Freshly idle locked permitted
GPU1 only; excluded GPU0 unchanged. Installed isolated Singularity simulator;
zero Cosmos/scorer/visual-judge calls, new weights, downloads, training or physical
actuation. No automatic retry, new starts or parameter sweep. Freeze source,
input and all twelve previous result hashes before execution; audit commands,
state, replay, resource/job records and retained outcomes. Save a small report
and synchronized entrypoints, preserve private raw runs, and close the allocation.

## Preserved setup failure; resume only the23 unrun slots

Source4e07bd0 stopped on the first baseline at action97, after one original-plan
command and before any recovery motion. Reset/96 admissions passed. A newly
introduced assumption that the controller base rotation stayed constant to1e−10
was false. Existing archived baseline states already show a rotation-matrix
change0.000672 and origin-position change0.407mm by128 under zero base commands.
This is a setup assertion failure, not evidence of a bad recovery grasp.

Freeze one frame-conversion correction before any recovery results: keep every
world waypoint fixed using the initial robot rotation, but convert world error
with the current robot-controller rotation, recording that pre-command matrix.
Do not alter controller gains, physical commands' clipping, waypoints, durations,
motion/grasp thresholds or state/replay admissions. The added CPU regression
checks a moving conversion frame with an unchanged world target.

Preserve original source, allocation, inputs, incomplete result and both failed
job records/hashes. Do **not** retry/replace218 base_hold repeat0. Run only the23
previously unrun slots under source02 and input02. The preallocated218 baseline
repeat1 executes its originally specified64 commands as a single unpaired
control; it cannot supply baseline repeatability. All eight recovery pairs and
three other baseline pairs retain their exact-command replay checks. Report one
invalid attempt and23 completed slots if all remaining work passes. A subsequent
integrity/runtime failure stops this resumption without another automatic repair.

There remain at most24 simulator attempts total. Include the33.05s failed job in
4320 simulator-GPU job seconds and its reference bytes in1GiB. Include the35.29s
failed coordinator in4500 total coordinator seconds; the second coordinator is
capped at4464s. No new model calls, parameter sweep, starts, full-task episodes or
successful-outcome filtering are allocated. The positive219 and route-across-all-
four-origins recommendation gates remain unchanged, with218's missing paired
baseline explicitly limiting interpretation.
