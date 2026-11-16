# Contact mechanics replay, 16 November 2026

**The recorded inward motion is blocked by wrist/machine contact in both inspected cases, while their mugs have different release outcomes.** This explains why detecting stalled hand motion alone is insufficient. It does not establish a causal contact intervention or a learned predictor improvement.

Two previously completed inward branches, 226 (native failure) and 234 (native success), are replayed from reset using their exact first 416 source-array commands. No alternative actions, new originating states, model calls or independent task outcomes are added. Both use the unchanged simulator/patches and GPU 1. Own jobs run under tmux with 240-second bounds; no retry.

| Case | At384 wrist/machine normal force | At400 wrist/machine force | At384 mug/machine force | Mug tilt at416 | Closest arm joint limit,376–416 |
| --- | ---: | ---: | ---: | ---: | ---: |
|226, original failure|75.12 N|53.24 N|0.954 N|90.03°|0.588 rad|
|234, original success|70.67 N|48.12 N|0 N|1.52°|0.453 rad|

In both cases, `robot0_link7_collision` contacts `coffee_machine_main_group_g6`. There are no active arm-joint limit constraints at the sampled boundaries; the arm Jacobian has full numerical row rank. The joint-margin observation argues against a hard joint limit as the observed explanation. It does not exclude all controller, torque or reachability effects.

At226 the mug also contacts machine geometry before opening, loses those contacts while tipping after opening, and contacts the counter by416. At234 the mug has no machine contact at384/400 and develops machine contact while settling upright after opening. The geometric names alone do not identify functional support surfaces. The contrast is consistent with different support/contact configurations; removing a contact or changing an approach would be required for a causal test. Both samples have strong wrist contact, so a new binary wrist-contact rule would not distinguish them. The independent legal hand-tracking rule had already failed3/8 and is not retuned.

Forces are MuJoCo telemetry at the last physics substep of each 20 Hz command boundary, not interval maxima or independently solved forces. Geometry selection, solver assumptions and privileged preparation limit transfer to physical robots. These values never become deployable scorer inputs or outcome definitions.

The CPU audit checks all62 frozen source and188 reference-file hashes, independently recomputes12 physics/private/proprio/RGB admissions, and matches all82 recorded hand/mug/quaternion boundaries exactly to the old task traces. Source arrays are frozen; the worker asserts every executed action matches the saved array. Replays end at416 without any native success or post-success stepping. A separate CPU addendum verifies both earlier empty-hand control RGB admissions from persisted private observation caches, strengthening the original audit without new rendering. One local SciPy quaternion-keyword incompatibility was corrected in the CPU auditor by explicit wxyz→xyzw reordering before the successful audit; no remote source, action, threshold or telemetry changed.

Three owned jobs succeeded and are terminal;105 worker seconds, GPUs1/2 idle, no listed compute process. [Audit and freeze](evidence/final-report.json) · [source freeze](evidence/freeze.json) · [study conclusion](../../docs/MUG_RELEASE_STUDY_CONCLUSION_2026-11-16.md).
