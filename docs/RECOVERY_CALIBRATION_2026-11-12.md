# Frozen short recovery calibration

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
