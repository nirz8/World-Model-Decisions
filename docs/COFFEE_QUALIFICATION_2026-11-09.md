# CoffeeSetupMug task qualification,9 November2026

User authorization: "run it" after the [eight-episode task recommendation](HARDER_TASK_SELECTION_2026-11-09.md). The [active frozen protocol](../configs/coffee-qualification-2026-11-09.json) preserves the original proposal.

Run seeds210–213 in layout/style1/1 and214–217 in2/2, one native sampled episode each. Use policy seed195, unchanged qualified BF16 Torch reference,32-action joint proposals and16-action executions (last8 at600), stop at first native success or600 model actions, after the official10 settling actions. Eight slots,38 queries each/304 total, no retries, replacements, branches or task fallback. Coordinator7200s, each model worker1500s and simulator700s. Shared-machine exclusions and immediate idle checks apply.

Freeze runtime control20Hz,12-dimensional environment commands from7-arm commands with fixed mobile suffix,3 native224 cameras and9 proprioception values, cached canonical instruction, splitB and unchanged native placement/cameras. Per-episode simulator setup and cached instruction must pass before inference.

Keep all full32 proposals and exact actual commands. Save legal observations at reset and each execution boundary. Privately record object pose, both-finger contact proxy, gripper distance, target-site distances, counter/machine contacts, and authoritative native success on every command. Native success is XY<4cm, Z difference<10cm and gripper distance>25cm; it adds no tilt or stability condition. Contact is a proxy, not proof of a mechanically stable grasp. Preserve full source-inventoried reference states compressed at all boundaries, storage cap12GiB across this allocation. These are for prospective replay qualification, not a claim of arbitrary restoration.

Audit all slots, source/input digests, timestamps/20Hz, native predicates, stopping, budgets, worker termination, snapshot inventories and source-array executions independently. Inspect actual camera sequences at grasp/transport/placement and summarize outcomes descriptively. All eight are development origins. No forecast-error rating for32-step predictions against trajectories replanned at16. No automatic visual-judge measurements or human ratings are claimed.

Strongest objections: harder aggregate outcomes may offer no within-state selection advantage; source ALOHA failures may not transfer; images can hide contact; the native predicate is coarse; horizon/feedback mismatches can create apparent prediction errors. The task must demonstrate usable competence and observable events before a separately frozen branching comparison is allocated. No new method is endorsed.

Completed9 November20:25:15 UTC:5 successes,3 failures,0 unknown/invalids;199 queries, all16 workers terminal. [Full completed report and next-design limits](../diagnostics/coffee_qualification_2026-11-09/README.md). The frozen protocol is preserved. Do not relaunch or infer further branching authority.
