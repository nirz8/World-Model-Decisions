# Later-decision DGX pilot: completed

Audited9 November2026. The frozen36-branch pilot and automated follow-up finished on8 November at22:36 Jerusalem (20:36 UTC). All36 branches are valid and complete, with matched nominal32 actual futures and no unknown measurements. [Frozen protocol](../../docs/CONTACT_DECISION_PILOT_2026-11-08.md), [configuration](../../configs/contact-decisions-2026-11-08.json), [full final audit](evidence/completed-pilot-audit.json).

| Starting state | Candidate195 | Candidate196 | Candidate197 | Physical behavior |
| --- | --- | --- | --- | --- |
| 206 | 0/3 successful | 0/3 | 0/3 | Withdraws without STOP contact |
| 207 | 3/3 successful | 3/3 | 3/3 | STOP contact at270, then withdraws |
| 208 | 0/3 successful | 0/3 | 0/3 | Withdraws without STOP contact |
| 209 | 3/3 successful | 3/3 | 3/3 | STOP contact at263, then withdraws |

There are18 successes and18 failures across four originating states. Within every state all three plans have the same outcome over all three declared continuation streams. First/native/uniform/leave-one-seed-out selection therefore all achieve0.5 on this fixed panel. The experiment now has successful and failed episodes, but **no measured within-state binary-success selection headroom**. An improved ranking cannot select a recorded successful alternative from either all-failure set. This does not establish that the states are unrecoverable, that more seeds would never help, or that selectors are population-equivalent. The utility remains success by500 total actions; speed is not substituted.

## Actual contact and predicted-picture evidence

Every branch has a complete analyst task trace. None of the18 failed runs contacts STOP or turns off at any point through500 actions. Their gripper reference distance is about0.10m at240 and greater than0.43m at272 for the representative candidate195; all failed candidates increase that distance over their32-action execution. All18 successful runs make STOP contact and switch off during that32-action window (action270 for207,263 for209), then finish after withdrawal. No branch opens the door or contacts START. These collision/latch labels are private simulator diagnostics, never deployable scorer inputs. Reference-point distances are not fingertip clearances or contact labels by themselves.

The final audit recomputes the saved command/image analysis exactly, verifies6,898 generated-model commands including four shared prefixes, and retains separate verification of8,640 replayed prefix commands. All36 actual32 snapshots are available. Small reconstructed-input changes do not flip native selection at any of the four declared sensitivity checks; that is not universal robustness evidence. Raw native values on the failing starts are approximately0.97–0.99, compared with0.79–0.85 on successful starts. They are discounted/native model outputs, not established success probabilities; no calibration or scorer repair is validated here.

For post-hoc visual inspection, one fixed candidate195/continuation195 is shown for every start, without cherry-picking a candidate for visual effect. The two failed examples predict a wrist view near the control while the actual camera withdraws substantially. The successful examples have more similar predicted/actual framing. This is a descriptive visual difference, not a blinded visual score or proof of decision-relevant predictor error. The nominal forecast and known training end clamp still limit timestamp interpretation. No human or automated numeric judgments are fabricated.

Ignored local illustrations: [four-start wrist comparison](../../outputs/contact_final_2026-11-09/four-start-wrist-comparison.png), [actual approach/contact traces](../../outputs/contact_final_2026-11-09/recorded-approach-and-contact.png). Their hashes are in the final audit. The full per-candidate galleries and original legal bundles remain under`outputs/contact_followup_2026-11-08/contact-02` and the original RAID run. No review ratings are requested.

## A concrete next hypothesis from existing commands

At224 the model generated32 commands; only its first16 were executed before the decision at240. The old chunk therefore still contains16 unused commands. The [cached-command contrast](evidence/cached-replanning-contrast.json) compares that unused tail with the first16 commands of each fresh240 proposal. In failing starts206/208, all three fresh proposals reverse the sign of the summed first translation command coordinate. In successful starts207/209 none does. For candidate195 the old-tail/fresh-head coordinate sums are206: +4.94/−14.15,208: +5.00/−14.60; successful starts retain positive sums. These are raw denormalized command sums, not measured TCP displacements. Other coordinates and the controller also affect motion.

This supplies a specific hypothesis: replanning may replace an unfinished approach with premature withdrawal. The unused old tail was not executed in this pilot, so whether it would press successfully is **unmeasured**. A suitable next control is finishing that cached tail versus fresh replanning, with the same initial state and16-step execution in both arms. This offers a meaningful strategy contrast from the existing policy rather than more small random variants of the same fresh behavior. It remains an exploratory hypothesis, not an endorsed method or a demonstrated fix. The [protocol appendix](../../docs/CONTACT_DECISION_PILOT_2026-11-08.md) makes the prospective24-branch control concrete; it has not been allocated or run.

## Execution, preserved failure and validation

Attempt01, source2cd5420/job`contact-pilot-20261108-01`, reached the first240-action prefix then rejected a wrong assumed absolute-clock origin. Captured initial time is1.0s, first command1.05s, final command13.0s;20Hz spacing is correct. No candidate proposal/branch ran in that attempt. Both worker jobs succeeded and cleaned up. [Startup/clock audit](evidence/startup-and-clock-audit.json) and original failed coordinator are preserved.

The corrected execution source236d2b0 used the captured initial time with unchanged1e-8 tolerance. All47 local CPU tests and seven new DGX contract tests passed before continuation. Job`contact-pilot-20261108-02` reused the original prefix/bundles/15 calls and completed with404 of624 allowed model calls, inside the original four-hour deadline. The read-only follower`contact-follow-20261108-02` (helpers e959304) completed all four checked exports and local analysis. All owned workers are terminal. Read-only9 November telemetry finds used GPUs1/2 idle; it grants no future reservation.

Reproduce final offline checks using fresh output paths:

```bash
python3 -B diagnostics/contact_decisions_2026-11-08/finalize.py \
  --figures /tmp/contact-figures-NEW --output /tmp/contact-final-NEW.json
python3 -B diagnostics/contact_decisions_2026-11-08/compare_replanning_commands.py \
  --output /tmp/contact-replanning-NEW.json
```

The scripts read existing completed data only. No new model/simulator execution is used for these results. Preserve all positive/failed evidence, the original78-trial all-success bank, and the retired early-picture review. Broader prediction-versus-scoring attribution remains unresolved until the action set offers useful outcome differences.
