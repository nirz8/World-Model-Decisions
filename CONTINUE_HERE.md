# Continue this investigation

**Active execution,9 November2026:** the user said "run it" after the eight-episode CoffeeSetupMug recommendation. Execute [the frozen qualification](docs/COFFEE_QUALIFICATION_2026-11-09.md), seeds210–217 in scenes(1,1)/(2,2),16-command feedback, native600-action limit, at most304 queries/7200s. Implement task-aware recording, preserve compressed reference states, audit and inspect all eight slots. No candidate branches, replacements, fallback tasks or training. This supersedes the earlier task-selection-only status for these eight episodes. Preserve all completed banks.

**Research direction,9 November:** investigated documented Cosmos Policy limitations and proposed **CoffeeSetupMug** as the next harder task: missed/lost grasp and placement, inside the released RoboCasa skill set. [Task design](docs/HARDER_TASK_SELECTION_2026-11-09.md), [source audit](diagnostics/task_design_2026-11-09/source-audit.json), [eight-episode proposal](configs/proposals/coffee-qualification-2026-11-09.json). Paper evidence concerns an ALOHA grasp example; the independent20-trial CoffeeSetupMug report is a scouting lead, not a result on our profile. Native task budget600 and16-command feedback are source-confirmed; the canonical instruction is in the hash-verified local cache. No model/simulator run was launched for task selection.

The proposed next allocation is eight native-distribution qualification episodes across scenes(1,1)/(2,2), seeds210–217, at most304 queries/7200s. Implement task-aware instrumentation/preflight first; existing diagnostic workers assume a microwave. All eight are development; no automatic branching, replacements, fallback tasks, training or visual ratings. Freeze a separate branching/horizon protocol only after inspecting competence, visible events and within-state choice opportunity. A harder aggregate task alone cannot establish that a better judge will help.

**Latest handoff,9 November: the24-branch control, read-only follower and independent analysis are complete. Do not relaunch any finished allocation.** [Completed report](diagnostics/replanning_control_2026-11-09/README.md), [protocol](docs/REPLANNING_CONTROL_2026-11-09.md), [small audit](diagnostics/replanning_control_2026-11-09/evidence/completed-control.json).

Both16-command arms succeed12/12 (3/3 each on206–209), with zero invalid/unknowns. Historical fresh candidate195/full32 succeeds6/12; normal16-step feedback recovers both previously failing starts while preserving successful controls. The primary new arms show no binary-success advantage. Do not turn earlier completion into a new utility or claim population equivalence from four inspected starts. Old/fresh predictions target different timestamps; no matched-horizon scorer improvement is tested.

Execution source899e277; DGX coordinator`replanning-control-20261109-01` finished14:44:08 UTC,105 queries/2703.48s; local follower`replanning-follow-20261109-01` finished14:44:55 UTC. All36 workers terminal; final GPU1/2 idle. Audits check7,655 commands,1,895 against original fragment/continuation arrays, and48 image/proprio boundaries. Full nonimage/physics admission passes with the existing RGB allowance; no tolerance changed. Source contact-02 result hash remains6261586fe1dc30deb13adb3f9a0119ffd0c1174a7e512d1d6976ffb6f66fdc4b.

Local full evidence:`outputs/replanning_followup_2026-11-09/replan-01/{analysis.json,mirror}`. Read-only summary/plot generator:`diagnostics/replanning_control_2026-11-09/finalize.py`. Inspected illustration:`outputs/replanning_final_2026-11-09/contact-distances.png`. Private snapshots remain on DGX. No visual ratings were produced.

Next: prepare a forecast/action/execution contract that supports a fair evidence comparison under the intended controller, and establish choice opportunity before further judging. No new experiment allocation follows automatically. Preserve all positive results; do not search states/tasks or change utility to create failures.

## Earlier completed-pilot handoff

Updated9 November2026. **Both the36-branch pilot and its read-only follower have finished successfully. Do not relaunch them.** Read the[completed report](diagnostics/contact_decisions_2026-11-08/README.md), CURRENT_STATE.md and the[frozen protocol](docs/CONTACT_DECISION_PILOT_2026-11-08.md).

## Result and next decision

- All36 slots valid/complete;18 successes,18 failures; all36 nominal32 actual images available. Starts206/208: all three plans fail under all three continuation streams. Starts207/209: all three succeed under all streams. Four originating starts, not36.
- No within-start observed binary-success headroom. First/native/uniform/leave-one-seed-out all have0.5 observed success on this fixed panel. Do not equate a zero conditional interval with practical/population equivalence or change utility to speed.
- Full contact traces explain the physical outcomes: failed runs never contact STOP or turn off, and their32-action candidate moves withdraw; successful runs contact STOP at263/270, switch off and then withdraw. Raw native values do not separate these successful and failed starts as success probabilities; they are not established calibrated probabilities. Do not claim a scorer repair from this observation.
- The next scientific decision concerns how to produce useful different plans at a suitable approach/press boundary. Current candidate sets offer no recorded successful alternative in failed starts. Future action proposals must retain matching action-conditioned predictions and the original utility; state selection, splits, budgets and review contract need a prospective protocol. No additional GPU/case allocation follows automatically. Offline source inspection/protocol preparation can continue; do not generate more cases just to obtain failures.

Concrete next proposal is in the protocol appendix: old224 plan's unused16 commands versus fresh240 plan's first16, followed by identical continuation. Cached evidence shows the main command reverses sign only at failing starts; old-tail execution success was unmeasured then; the new completed control above now measures it. The proposed24 branches keep all four development starts and both16-step arms, use at most384 new calls/10800s, and were separately allocated and completed; see the latest handoff above. This is a controller/replanning diagnostic, not a matched-future scoring test; preserve differing prediction timestamps. Its authority is the user's separate9 November approval, not the completed pilot's allocation.

## Authoritative terminal records

DGX job`contact-pilot-20261108-02` succeeded on8 November20:36:08 UTC (22:36 Jerusalem). Run:`outputs/contact_decisions_2026-11-08/contact-02`, frozen execution source236d2b0. Local follower`contact-follow-20261108-02` succeeded at20:36:34 UTC. All four exports were imported; no job from this allocation remains live.

Local final files:`outputs/contact_followup_2026-11-08/contact-02/analysis.json`, `result.json`, `remote-terminal.json`, `mirror/origin206` through`origin209`. Read-only finalization script:`diagnostics/contact_decisions_2026-11-08/finalize.py`. It recomputes saved analysis exactly, verifies6,898 model commands plus the separately audited8,640 prefix-replay commands, and summarizes all36 task traces. Small report:`diagnostics/contact_decisions_2026-11-08/evidence/completed-pilot-audit.json`. Figures:`outputs/contact_final_2026-11-09`. The picture index is analyst inspection, not an active human scoring request; no real automated visual-judge run occurred.

Preserve failed attempt01 (`contact-pilot-20261108-01`, source2cd5420). Its audit assumed the wrong absolute simulator clock after the first prefix. The corrected continuation reused that240-action prefix/15 calls, kept the original deadline and finished with404 total calls. Do not repeat the prefix or overwrite old records.

## Working constraints

The user's9 November preference makes DGX the sole active compute/planning context. Keep updates focused on research results and next decisions. Historical hardware notes stay archival. Keep the accepted DGX software-equivalence working assumption and prior strict RGB failures distinct from measured outcomes.

DGX GPU0 stays UUID-excluded; no reset or FP32 retry. Read-only9 November telemetry finds the used pair1/2 idle; recheck immediately before any newly authorized GPU job. Use bounded isolated workers, exact IDs and RAID bulk storage. No shared-machine permission/driver changes, policy training, physical actuation, task search, new method or public push is authorized by this completed pilot.

The original78-trial bank is complete/all-success, with its original review retired; never duplicate its collection or invent ratings. Preserve the earlier three-case pilot, all failed evidence, clean pinned upstream checkouts and the original positive JEPA/DINO bank. Read AGENTS.md, README.md, docs/DECISIONS.md, docs/STACK_DECISION.md and the experiment program before a new research allocation. Keep current/continue/decisions synchronized.
