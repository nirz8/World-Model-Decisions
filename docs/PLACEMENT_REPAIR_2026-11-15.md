# Bounded post-pickup diagnosis and placement repair — 15 November 2026

Authorization: the user requests investigation of the post-pickup failure and work toward a complete plan for matched predicted/actual comparisons. This is a new allocation; all previous allocations remain closed.

## Saved-data diagnosis

Reuse all 24 targeted-grasp task traces from the completed full-task comparison. Record the first negative gripper command after192, mug distance at that command, first placement-region entry, loss of finger contact, and final native outcome. Opening early is a measured association, not a proved unique cause: carry geometry, handoff distribution shift, collisions and loss of grip can also matter. The original successful control at219 opens inside the region. Preserve all old results and failures.

## Frozen intervention before simulator outcomes

Four existing development origins218–221, scene1/1; both exact recorded rim and handle grasps; repeat0 records a geometric controller, repeat1 replays its exact numerical commands. Sixteen bounded simulator jobs, at most240s each,4500s coordinator,1GiB compressed state references, zero model calls, weights, training, judges, new origins, replacements or automatic retries. Repeat1 checks repeatability, not statistical independence. GPU1 only, fresh idle check and lock for every job; excluded GPU0 untouched.

Reset and replay the same96-command prefix and96-command grasp. Independently admit states0,96,192 using the unchanged physical/nonimage/proprio and RGB gates. The input pack is copied from the completed allocation and hashed before execution; earlier result and failure hashes stay frozen.

At192 freeze the actual gripper-site orientation, mug centre, actual mug bottom offset and target site. Define outward as normalized horizontal vector from target to mug. Desired centre is target plus15mm outward, and Z is targetZ minus bottom-offsetZ plus3mm. Keep the current gripper-site orientation, current controller base-frame conversion and unchanged native gains, friction, force and integration. Limit each delta component to0.3 (15mm/0.15rad). Closed-grip object-position feedback moves the EEF by the desired-minus-current mug displacement. Lift to desiredZ+25mm for32 commands; carry at that height for80; lower for48; settle until at least192 post-handoff commands. Open only after four consecutive commands within12mm in XYZ of the frozen desired centre. If this gate is never met, keep trying closed until the native600-command limit; do not manufacture a completion result. After opening, freeze the EEF release position, hold it open24 commands, lift45mm for32, withdraw340mm along outward for64, then hold until success/600. Native first success always stops execution.

Capture legal RGB/proprio bundles and compressed references at0,96,192, every32 commands thereafter, release and terminal. Record all exact7D/12D actions, current controller frame, current actual site rotation, geometric targets, contacts, mug/target/hand positions, and timing. The proposer is privileged and is not a deployable learned policy. Geometric telemetry never enters a scorer/model input.

## Interpretation, objections and next comparison contract

Primary utility remains unchanged native success by600 total commands including prefix/grasp. Recompute every native predicate from positions; preserve unknown/incomplete jobs as such, not failures. Report uprightness and support separately: native success is spatial and does not prove a stable upright placement. This is development on known cases, not held-out generalization or an isolated prediction-quality intervention.

The main objection is that a scripted geometry controller can solve a narrow task without making the learned policy or its forecasts better. Its purpose is to obtain a genuine successful action alternative and diagnose whether carry/release coordination is sufficient. Do not endorse it as a new research method. A subsequent frozen forecast stage may condition on identical recorded32-command segments, using legal current RGB/proprio only, and compare their predicted versus actual endpoints. Cosmos cannot represent an entire multi-stage controller as one32-command future. Do not compare an unconditioned joint forecast to different executed actions or claim causal attribution to prediction quality. This protocol allocates simulator diagnosis only; a separately frozen, bounded conditional-forecast stage can follow under the user's comparison goal once exact successful action arrays exist.

No outcome-dependent target changes in this allocation. Any repair after inspecting results needs a new prospective amendment preserving these outcomes, never a silent rerun.

## Completion and retained results

Completed and independently audited 15 November2026. See [the joint report](../diagnostics/placement_repair_2026-11-15/README.md). Stage1 completes2/8 unique cells (4/16 executions including exact replays); stage2 completes4/8 (5/9 executions). Three stage2 cells pass the separately frozen upright/steady reference screen. All native outcomes and failures are retained, and the unchanged first384 commands/state are independently checked. This allocation is closed; do not relaunch it. No new future/model comparison was executed.
