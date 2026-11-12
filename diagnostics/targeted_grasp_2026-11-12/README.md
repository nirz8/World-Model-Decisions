# Completed mug/handle-targeted grasp diagnostic

**Both explicit target recipes rescue all three previously missed-grasp starts:
218, 220 and 221.** Each lifts the mug with sustained contact from both fingers,
and each exact-command replay gives the same result. The known-positive 219
control also remains positive. All 24 planned runs complete; no invalid,
unknown, replacement or retried slots occur.

This is a **privileged simulator-geometry diagnostic**: the target uses the actual
mug pose and collision geometry. It establishes a feasible grasp alternative in
these four development states. It does not establish a camera-only planner,
a Cosmos improvement, full-task success or a benefit from better predictions.

[Frozen protocol](../../docs/TARGETED_GRASP_2026-11-12.md),
[execution protocol snapshot](evidence/protocol.json),
[independent terminal audit](evidence/terminal-audit.json),
[local geometry/path analysis](evidence/final-report.json),
[picture inspection and checks](evidence/inspection-and-checks.json),
[source/input inventory](evidence/allocation.json).

![Measured mug lift](evidence/comparison.png)

## What ran and what happened

Reuse the exact 96-command prefixes of four existing CoffeeSetupMug scene1/1
starts, 218–221. Three plans each run 96 further commands at 20 Hz (4.8 seconds):
the original 32 commands plus 64 holds; an explicit rim-wall pinch opposite the
handle; and an explicit outer-handle-bar grasp. Each targeted recipe opens and
retreats 10 cm, aligns above its target, descends, closes, lifts 6 cm and holds.
The mug pose freezes once after opening at step108. Native gains, gripper force,
friction, controller and object geometry are unchanged.

Each first execution records its actual commands. The second resets and replays
that exact array. These are twelve deterministic transport pairs, not 24
independent stochastic trials. All twelve complete hand, mug, orientation and
gripper-joint paths are byte-identical between paired executions.

The table shows **both-finger contact count over the last eight commands; mug
height change from step96**. Every paired execution gives the same numbers.

| Start | Original32 + hold | Rim target | Handle target |
|---|---|---|---|
| 218 | 0/8; -10.18 mm | 8/8; +47.21 mm | 8/8; +43.64 mm |
| 219 | 8/8; +48.21 mm | 8/8; +57.68 mm | 8/8; +45.10 mm |
| 220 | 0/8; -0.00 mm | 8/8; +59.12 mm | 8/8; +51.50 mm |
| 221 | 0/8; +0.02 mm | 8/8; +59.62 mm | 8/8; +56.95 mm |

All eight targeted plan/start combinations have 8/8 final contacts and 0/8
counter contacts. The three missed original plans have 0/8 finger contacts and
8/8 counter contacts. The original 219 control has 8/8 finger contacts, no counter
contact and a positive lift. Thus both targeted recipes rescue all three missed
baseline starts under the unchanged >=4/8 contact and >=20 mm lift screen.
Contact and height remain separately reported; the screen is not eventual utility.

7/8 first targeted trajectories pass the frozen pre-close <=10 mm/10-degree
pose screen. The 219 handle approach has 13.03 mm position error at pre-close,
so it fails that diagnostic even though it subsequently grips/lifts the mug.
No point, duration, gain or threshold was tuned after physical results.

## Setup, frames and preserved geometry diagnosis

The first CPU-only compilation resolves 16/18 installed mug meshes. A low handle
and a sparse vertex layout expose weaknesses in the initial centre estimate.
That report and source41941f1 are preserved. Before any grasp result, the generic
rule changes to a fixed-seed whole-cloud circle fit and opposite radial support;
the second and last CPU check resolves all 18 meshes. Neither CPU check creates
or resets a task environment, executes physics integration, or calls a model.
[First report](evidence/tg01-geometry-report.json),
[final report](evidence/tg02-geometry-report.json).

The measured Panda pad axis is local X; its midpoint is 3.6 mm behind grip_site.
The native legacy EEF quaternion is the robot-body orientation, so commands use
the actual gripper-site matrix. Targets incorporate compiled mesh/geom offsets
and the pad midpoint. Commands convert world position/orientation error through
the current controller base frame at every step. The target point/orientation
is frozen after opening, with no contact/outcome-driven adjustment.

Local replay of geometry fitting verifies all 16 targeted saved collision clouds.
An independent construction verifies all 16 world target poses, frozen at the
recorded step108 mug pose. NumPy/SciPy independently recompute all 768 first
feedback commands, alongside the separate stdlib audit. Maximum local command
error is 2.22e-16; maximum world-pose
error is 0.

Four upright engineering sheets were inspected, covering all twelve representative
plan/start sequences at96/148/164/184/192 plus final left/right views. Actual views
support the measured held/lift differences; no missing/black/orientation/channel
defect is apparent. These are engineering observations, not invented human
labels or automated visual-judge answers. Paired numerical paths and endpoint
state/image admissions independently cover the repetitions.

## Meaning for the research question

These states admit successful short grasps: the earlier offset/timing alternatives
had not supplied them. Explicit geometry targeting now gives a useful candidate
contrast for grasp feasibility. Multiple things change together (target location,
wrist orientation, approach and timing), so this does not isolate a single cause
of the original model failure or prove that a predicted future lacked information.

The next useful step is a separately frozen full-task continuation comparison
that retains all four starts and the successful original control. First establish
whether these rescued grasps improve the unchanged native 600-action task outcome.
Only then can a matched predicted/actual-future comparison test whether the
scorer chooses the better plan. The 96-command script exceeds the native
32-command forecast contract; action representation, horizon and continuation
must be explicitly matched before that comparison. Privileged object state must
stay out of deployable scorer inputs. This recommendation allocates no new job.

No new forecast, value score, judge, full-task continuation or training ran here.
Native success was not observed by192; false at192 is not a 600-action failure.
Both native full-task utility and prediction-improvement effect remain unknown.
Four previously inspected development starts and exact repeated arrays do not
establish generalization, robustness or a learned policy repair.

## Audit, cost and closure

Frozen execution source `f84a8c9f3d9ea0b62c58616d1249dac1737013f6`. All 27 registered jobs succeed
and terminate: 24 simulator jobs, two CPU geometry checks and one coordinator.
Coordinator finishes 2026-11-12T18:58:39.288420+00:00.
Simulator GPU-job time 963.31s <=4320s;
CPU checks 5.94s <=600s; coordinator
1058.90s <=4800s. GPU1 is idle at the terminal audit.

Independent verification covers:

- 4,608 actual commands against source arrays/recipe and 20 Hz telemetry;
- 68 reset/96/original128/repeated-terminal admissions, with unchanged tolerances;
  all physics/nonimage/proprio exact; four image comparisons differ in only two
  one-level channels each, and all twelve repeated-terminal images are exact;
- twelve exact-command endpoint pairs and twelve byte-exact complete recorded hand/mug/gripper paths;
- 134 frozen source hashes, 154 input hashes, 13 unchanged earlier result hashes
  and 30 preserved setup-failure hashes;
- both CPU geometry report/provenance/job-result controls and
  124,180,584 compressed reference bytes with file/decompression checks;
- 124 CPU unit tests and 13 candidate-contract diagnostics passed before execution.

[Private export manifest](evidence/export-manifest.json): 177,329,739 bytes,
1268 regular files, SHA256 `a0732e2988b48f6272e08b7816f8a86239ea2d40cebedb7dd3f4c0b7a32092c0`. Hash and size were
verified before safe extraction. Raw states, arrays and inspection sheets stay
private/ignored in `outputs/targeted_grasp_2026-11-12/mirror` and on DGX.

The allocation is closed. No further collection, scoring, tuning, retries or
full-task batch is allocated. Earlier banks and failure evidence are preserved.
