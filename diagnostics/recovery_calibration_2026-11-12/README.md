# Completed short grasp-recovery calibration

**The larger hand movements work and repeat, but neither recovery route rescued
any of the three previously missed-grasp starts.** The minus route passes all
four motion checks at all four starts. The plus route passes at three starts;
its return at218 misses the frozen10mm tolerance by1.72mm. Both routes make
contact and lift at219, where the original plan already works. No further
full-task batch with these routes is justified by the frozen recommendation rule.

This is short development calibration: **zero new model calls and zero full-task
trials**. It does not measure a prediction improvement or eventual task success.

[Frozen design and setup amendment](../../docs/RECOVERY_CALIBRATION_2026-11-12.md),
[source01 protocol](evidence/protocol-source01.json),
[source02 protocol](evidence/protocol-source02.json),
[full analysis](evidence/final-report.json),
[independent audit](evidence/terminal-audit.json).

![Actual hand paths and mug contact/lift](evidence/comparison.png)

## What ran

Four existing development starts218–221, CoffeeSetupMug scene1/1, exact96-command
prefixes. Each calibration then lasts64 commands,3.2 seconds at20Hz. The
original-plan control executes its original32 commands and holds for32 more.
The two recovery routes open, retreat4cm, shift4cm to opposite sides, return
diagonally to the original hand position, close, and lift4cm. Targets use the
initial robot frame; commands convert world error through the current robot
frame, clipped to±0.8 at the unchanged0.05m translation scale. No object pose,
contact, success or image enters the command calculation.

Each first execution records its actual commands, and the second independently
resets/replays that exact array open loop. This tests transport repeatability,
not independent continuation outcomes or stochastic robustness. All attempted
slots are retained. One setup attempt is invalid and preserved;23 slots complete.
The218 original-plan control has only one valid execution. There are eleven
complete command-replay pairs: eight recovery pairs and three baseline pairs.

## Physical motion and grasp evidence

Across the eight first recovery trajectories, actual retreat is39.73–40.34mm,
signed lateral displacement39.80–40.74mm and final hand lift39.63–40.02mm.
Return error ranges0.19–11.72mm; seven of eight trajectory/start combinations
pass all predeclared motion limits. The plus route at218 fails only the return
limit:11.72mm against10mm. No duration, amplitude, gain or threshold was tuned
after these results. All eleven repeated hand and mug-body paths are bit-exact.

The table reports **both-finger contact count over the final eight commands**
and **mug height change from step96**, not task success:

| Start | Original32 + hold | Recovery minus | Recovery plus |
|---|---|---|---|
|218|0/8 contact; −10.18mm|0/8; −10.18mm|0/8; −10.18mm|
|219|8/8 contact; +48.27mm|8/8; +19.06mm|8/8; +18.48mm|
|220|0/8 contact; approximately0mm|0/8; approximately0mm|0/8; approximately0mm|
|221|0/8 contact; +0.021mm|0/8; +0.021mm|0/8; +0.021mm|

Paired executions give the same measurements. The known-positive219 baseline
passes the frozen contact-plus20mm-lift screen. Both219 recoveries have
sustained contact and visible lift, despite falling0.94–1.52mm below that screen.
Their screen result is false; **that does not mean “not holding the mug.”**
The criterion and all raw measurements are preserved, with contact and height
shown separately. No generic visual judge or exact human/model agreement gate
is involved. At218/220/221 neither route creates sustained two-finger contact
or a lifted mug at the calibration endpoint.

Four engineering sheets were inspected: all twelve representative plan/start
cases, wrist views at96/140/148/160 and endpoint left views. No obvious missing,
black-frame, orientation or color-channel defect appeared. These are actual
calibration views, not generated futures or new human semantic labels.

## Preserved setup failure and correction

Source`4e07bd0dcdc01e13d26e9539b361d1e4d0b66c41` stops the first218 baseline at97,
after one original-plan command and before any recovery command. Reset and96
admissions pass. The new assertion that the robot controller's base rotation
stays constant to1e−10 is false. Existing archived baseline states already show
an origin-position change0.407mm and rotation-matrix change0.000672 by128 under
zero base commands. This is a setup assertion failure, not a failed grasp result.

Source`0044cfadb551505880ed46ace16b22aa98301939` freezes the correction before
any recovery result: fixed world targets, current-frame error conversion,
with a CPU regression and unchanged controller/waypoints/gains/clipping/motion
and grasp thresholds/state allowances. Only the23 unrun slots execute afterward.
The invalid218 baseline repeat0 is never retried or replaced; its preallocated
repeat1 is a single unpaired original-command control. All original files,
source01 Git objects, failed worker/coordinator and incomplete outcome remain.
See [preserved failure](evidence/preserved-setup-failure.json) and
[original stderr](evidence/preserved-setup-failure-stderr.txt).

## What this resolves, and what remains

The command interface can produce the intended centimetre-scale lateral/vertical
movement, and those recorded commands replay consistently. Increasing approach
path diversity alone has not created a useful grasp alternative at the failed
starts. By construction, these scripts return to the original robot pose;
they do not choose a corrected mug/handle-relative grasp point. That is a
specific limitation of this proposer, not a demonstrated universal cause of
Cosmos failures or proof that useful predictions are absent.

The frozen rule requires a route that passes motion at all four starts, the219
positive control, and a held/lift rescue where the baseline screen is false.
The minus route passes motion but has no rescue; the plus route has no rescue
and also fails one motion check. Neither triggers a full-task recommendation.
The near-threshold219 cases do not change that conclusion: the baseline already
works there. No successful or informative start is substituted into this bank.

No full-task continuation, new predicted future, value score or future-quality
selection comparison ran here. Native false at160 is not a600-action failure.
The64-command calibration is not the previous32-command forecast contract, and
explicit physical-array agreement does not qualify a future latent-action
representation. Four previously inspected states in one scene, one invalid
baseline slot and eleven deterministic pairs limit generalization. Contact/lift
proxies do not establish eventual utility.

The next design should target a new grasp point using mug/handle geometry and
verify it in short replays. A simulator-geometry target can first be a clearly
labelled diagnostic positive control; an observation-based proposer needs its
own qualification. Such privileged targeting would not establish a deployable
planner, and object state must stay out of scorer inputs. Before comparing
predictions, match action representation, horizon and continuation and establish
full-task utility differences in a bounded retained bank. This is a prospective
recommendation, not an allocated task, parameter sweep or new campaign.

## Audit, cost and closure

Source02 coordinator finishes15:59:56 UTC on12 November2026,17:59:56 Jerusalem.
Its981.61s plus the preserved35.29s first coordinator total1016.90s, about17min.
Simulator-GPU job time including the failed attempt is924.11s, within4320s.
All26 registered jobs are terminal:23 simulator jobs and the second coordinator
succeed; the original simulator/coordinator failures are preserved. GPU1 is idle
at closing audit. No other GPU, model, new weights, download, training, physical
actuation or publication is used by the calibration.

The independent audit and local calculation verify:

- 3777 actual commands against source arrays/recipe, including all97 commands
  in the invalid attempt;20Hz timestamps and native telemetry agree;
- 55 reset/96/original128 state admissions: physics difference0 and exact
  nonimage/proprio; only three image comparisons differ, by2–4 one-level
  channels within the unchanged development allowance;
- eleven terminal replay comparisons exact in physics, nonimage and RGB, and
  entire hand and mug-body paths bit-exact;
- 512 first-recovery commands independently recomputed bit-exactly with NumPy,
  plus the separate stdlib formula audit;
- 130 source02 file hashes and130 source01 Git-object hashes, frozen inputs,
  thirty preserved-failure hashes and twelve previous result hashes unchanged;
- 120,647,325 reference bytes with file/decompression checks;
- 120 CPU unit tests plus13 candidate-contract diagnostics pass.

[Private export manifest](evidence/export-manifest.json):198,040,231 bytes,
SHA256`d2b9f7ce54e7a43034ffd9d97b92a4f8b63df6fd445d8f873dc27e407764bab4`,
verified before safe extraction of1341 regular files. Raw states, arrays and
inspection sheets remain private/ignored in
`outputs/recovery_calibration_2026-11-12/mirror` and on DGX. The small analysis,
source inventories, preserved failure and plot are versioned here.

The calibration allocation is closed. No further simulator/model jobs, full-task
batch, replacements or automatic retry are allocated.
