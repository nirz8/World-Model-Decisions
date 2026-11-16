# Fresh varied mug release qualification 16 November 2026

**Status: completed and closed.** See [study conclusion](MUG_RELEASE_STUDY_CONCLUSION_2026-11-16.md). No automatic relaunch, new cases or training. Frozen protocol text below remains historical; gates and prior outcomes are preserved.

The user authorizes continuing the suggested study for at most six hours, with tmux persistence. Window:15November23:59:40 to16November05:59:40UTC (01:59–07:59 local). No new job starts after05:49:40UTC. This source freeze allocates eight new scripted preparations and24 release branches plus two fixed exact-command replays. Predictor/scorer training is conditional on an independently audited pass and a separate data/source freeze; policy training, physical actuation, downloads, task/state replacement and old closed allocations remain excluded.

## Fixed design and main objections

Reset eight fresh seeds222–229 in CoffeeSetupMug scene1/1. Use the same archived218 first96 native commands solely as an open-loop reach initializer, then the pinned96-command geometry-targeted rim/handle grasp, then192 privileged object-feedback carry commands. The new starts do not establish frozen Cosmos policy competence. Retain every preparation failure and early native success without replacement.

The eight cases form one2x2x2 balance: rim/handle, radial carry-target offset minus/plus20mm, and height offset0/10mm. Assignments and GPU placement are frozen in [the configuration](../configs/mug-release-varied-2026-11-16.json). These are modest perturbations around the qualified carry target; no success labels choose offsets. One fresh episode per condition is a development screen, not a factorial effect estimate. The inherited reach initializer may fail on unfamiliar objects. Such failures indicate preparation coverage limits rather than prediction failures.

At384, three candidates freeze the actual current hand pose/orientation: hold here,15mm down or30mm inward. Use the same pose controller and0.3 six-axis cap,16 held commands and16 opening commands, maintaining each target during opening. Report actual400 displacement and target error. The shared184-command continuation uses416 hand pose,45mm lift for32 commands then340mm outward, with gripper0. This is the same policy across arms, not identical numerical command arrays. The outward direction and preparation use privileged geometry; no deployable vision-only claim follows.

Record legal views/proprio at0/96/192 and every8 commands from320 through448, then every16 and terminal. Capture full compressed reference states at0/96/192/384/400/416/448/terminal as applicable. Prefixes stop at384; every branch reconstructs exactly their384 recorded commands and independently admits0/96/192/384 under unchanged1e-10 physics, exact nonimage/proprio and RGBmax1/<=300channels. Native first success ends execution; otherwise600 total actions including prefix. Unknowns, missing future endpoints, unavailable decision states and native-positive tilted placements remain explicit. Secondary10-degree/contact/stability quality never changes native utility.

Two predetermined repeat slots:222/here and229/lower. They execute recorded full command arrays on the same GPU, not another controller sampling attempt. Preserve all completed and failed attempts; an existing nonterminal/failed slot is never automatically rerun. A prefix ending before384 makes its three branches unavailable, not failed task measurements and not replacement allocation.

## Frozen screen and baselines

A held-mug precondition requires a20mm lift relative108 and>=4/8 last both-finger contacts at192, plus>=4/8 contacts at384. Report it for all eight; run every available branch even when it fails this condition so the full preparation outcome remains visible.

Learning requires all of these:

- At least six held-mug origins with valid complete candidate panels.
- At least12/16 moving candidates within3mm/3degrees of their pose targets at400; report the eligible denominator if a start is unavailable.
- Native measured ceiling exceeds the best fixed candidate by at least two completions across at least two origins. Keep every tie.
- The frozen64-step actual-future physical score recovers at least two completions over the best fixed rule.
- The analyst-only current-full-state static-geometry rule does not already match the measured ceiling.

Use the existing physical score: negative horizontal mug/target distance divided40mm plus absolute vertical distance divided100mm. Apply it to actual416 and448 mug states as hindsight readout diagnostics. Current static geometry adds the candidate's requested displacement to the current mug position before scoring, ignoring contact dynamics. It is explicitly privileged. If that rule exhausts headroom, stop the local dynamics-learning slice under accurate-current-state access; this does not prove a legal visual geometry rule works or reject the value of vision/perception. Report each fixed plan, uniform, this diagnostic, both actual-future readouts and the finite-bank ceiling. Leave out no origin because choices tie.

The principal objections are universal correction, simple geometry, inherited initializer coverage, limited origin count and an unqualified current-state visual estimator. An apparent gain over a weak baseline does not automatically justify training. If the screen fails, close this block and reassess rather than grow the same bank or sweep offsets.

## Persistence and bounds

All long work uses `tmux -L wmd`, via the versioned job runner. The first session is `wmd-mr03-coordinator-01`. Every simulator process is separately bounded by240seconds and its own process group. Total maximum34 simulator jobs, coordinator10500seconds, compressed references1GiB and outputs2GiB. Only freshly idle locked GPUs1/2, with fixed case/device placement and GPU0 excluded. No other process is terminated.

Atomic remote `checkpoint.json`, immutable per-job results and flushed per-command logs make progress inspectable after a chat or SSH disconnect. The coordinator checks a `PAUSE` file between trials. An already running bounded trial completes and saves; no in-flight physical state is guessed or restarted. To resume after a requested pause, remove that flag only on user authorization and launch a new coordinator serial. The unchanged slot IDs skip succeeded trials and stop at failed/nonterminal slots. A later six-hour window requires a separately recorded deadline authorization.

Remote bulk root is `/raid/users_data/nsassy/World-Model-Decisions/outputs/mug_release_varied_2026-11-16`. Source, common inputs and24 earlier evidence digests are frozen before the first new trial; prepared prefixes are sealed before branching. Final independent CPU audit precedes any learning allocation. Raw trajectories stay ignored; only small summaries are versioned.
