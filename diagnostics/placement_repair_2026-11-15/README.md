# Post-pickup diagnosis and complete reference plans — 15 November 2026

**Working full-task plans obtained.** The changed release controller completes **4/8 existing origin/grasp cells**, including **3/8 upright, steady reference placements**. The previous learned continuation completed 0/24 targeted-grasp trials. The first geometric controller completed 2/8 cells. These are four development origins with two grasps each, not eight independent scenes or a held-out success rate.

[Review all final pictures and a complete saved-snapshot sequence](../../outputs/placement_repair_2026-11-15/review/comparison.html). [Exact audit and analysis](evidence/analysis.json).

![One complete upright reference](evidence/working-plan-final.png)

## Simple explanation

Pickup was working. The learned continuation then opened outside the placement area in 23 of 24 saved targeted-grasp runs; 22 never entered it. Successful original 219 controls opened inside it. This is direct behavioral evidence, not proof that one internal model defect caused all failures.

We tested an explicit sequence: hold the mug, lift enough to clear the tray, carry it toward the dispenser, lower it, release, then withdraw. Our first release condition was too precise for most fixed grasps, and the controller kept holding. Several held mugs contacted the machine while position error persisted. This supports a clearance/contact limitation; the exact colliding robot/fixture component was not localized.

A separately frozen test changed only the release condition so a well-positioned mug could settle onto the tray after opening. It converted **218 rim; 219 handle** from failure to success. All eight comparisons have identical first 384 commands and 385 logged task frames, and the 384 physics/nonimage/proprio/image admissions pass. The changed release condition is sufficient in these two cells. It is not a universal fix: 219 rim opens and tips to 78.07°, and three other cells remain closed. All failures are retained. In 219 rim, tilt exceeds 10° and XY leaves the native region at 439, during stationary opening; scheduled hand lift starts 460 and withdrawal 492. Thus the placement begins going wrong before withdrawal. [Saved timing detail](evidence/failure-detail.json).

The released learned-policy continuation generates one joint action/future/value proposal and executes its first 16 actions at each feedback boundary; it does not run a candidate-selection veto based on the value. See the frozen execution source in `scripts/run_grasp_completion.py`. We have not established that the policy recognized these actions as failures and deliberately chose them anyway. Handoff distribution shift from our targeted grasps and later geometry/coordination remain plausible mechanisms.

## Results with the unchanged task rule

| Origin | Grasp | Learned continuation | Precise release gate | Hover release gate | Final hover tilt | Separate usable reference |
|---|---|---:|---|---|---:|---|
| 218 | rim | 0/3 | no | yes | 1.30° | yes |
| 218 | handle | 0/3 | no | no | 4.15° | no |
| 219 | rim | 0/3 | no | no | 78.07° | no |
| 219 | handle | 0/3 | no | yes | 0.47° | yes |
| 220 | rim | 0/3 | no | no | 6.93° | no |
| 220 | handle | 0/3 | yes | yes | 15.28° | no |
| 221 | rim | 0/3 | no | no | 5.44° | no |
| 221 | handle | 0/3 | yes | yes | 0.00° | yes |

Learned-continuation counts reuse three completed streams 195/196/197 per cell. The new controllers are deterministic: one first execution per cell, eight exact replays in stage 1 and one predeclared 218-rim exact replay in stage 2. Do not count these replays as independent trials. Stage 1 has 4/16 native-positive executions; stage 2 has 5/9. Zero unknown/invalids or replacement slots.

Native utility stays the first original `CoffeeSetupMug` success by 600 total commands: XY distance<40mm, absoluteZ distance<100mm and hand distance>250mm. All 96 prefix and 96 grasp commands count. Success stops on its first occurrence. No utility threshold was relaxed.

A useful upright reference is a separate diagnostic frozen before stage 2: native success, terminal tilt<=10°, machine contact, no counter contact and last 8 mug-position span<=2mm. **220 handle remains native-positive and fails this quality screen** at 15.28°. It is not relabeled as a native failure. 218 rim, 219 handle and 221 handle provide the usable references. Stability is measured over the recorded final window, not an unrun long-term test after the simulator stops.

![Paired controller outcomes](evidence/outcomes.png)

Across this development bank, always-handle obtains 3/4 native successes, always-rim 1/4 and an outcome-informed bank ceiling 4/4. This ceiling is hindsight, not a deployable selector. For upright/steady references the bank ceiling is 3/4; 220 still lacks one. The learned model and its weights were not repaired by supplying privileged geometric commands.

## What this enables for the research question

There are now real successful and unsuccessful action alternatives. The next comparison can focus on the release decision at a common held-mug state: two fixed 32-command plans, their own matched predicted/actual endpoints, and one identical withdrawal continuation. This avoids calling a whole multi-stage controller one 32-command Cosmos forecast. The pinned PandaGripper source confirms zero gripper commands preserve its opening accumulator, which can keep that continuation identical across branches.

[Concrete prospective comparison design](../../docs/POST_PICKUP_COMPARISON_NEXT_2026-11-15.md). It includes an opening-rule baseline, scorer uncertainty and an actual-legal-endpoint evidence ceiling with a codec control. The opening rule can solve a deliberately simple control: this is a qualification comparison, not a proposed novel method. No new forecast or value calls were made here, and no prediction-quality or selection benefit has been measured. The old policy's joint 32-action future is not automatically action-matched to its realized 32-step trajectory when feedback replaces its last 16 commands.

## Protocol, provenance and audit

- [Stage 1 frozen protocol](../../docs/PLACEMENT_REPAIR_2026-11-15.md), source `3632038e5db4e95e775af274ff57c7dacbad24c9`: 16 simulator jobs, 240s each maximum, 4500s coordinator; no model/judge calls. Complete in 1251.91s.
- [Stage 2 frozen protocol](../../docs/PLACEMENT_RELEASE_2026-11-15.md), source `bbc83f013a1f5c1ef471292be2ad33d7b89345fa`: 9 simulator jobs, 240s each maximum, 2500s coordinator; no new origins, models or judges. Complete in 685.93s. Both protocols were committed before their outcomes; stage 2 began only after stage 1 closure.
- Existing 218–221 scene 1/1, reset plus exact 96 prefix and 96 recorded rim/handle grasp; fresh idle locked GPU 1 per job. Official simulator/controller gains, fixed-body commands, 20Hz and 600-command task horizon unchanged. No arbitrary state restoration.
- [Stage 1 terminal audit](evidence/repair-terminal-audit.json) and [stage 2 terminal audit](evidence/release-terminal-audit.json) independently verify source arrays, native positions/clock/predicates, feedback-frame math, compressed state hashes, legal observations, job provenance and finite storage/time limits. Historical source versions are preserved as exact Git objects when the second checkout updates the release-gate hook.
- Local re-audit checks **13,957 source-array commands**, **13,982 geometric native predicates**, **5,833 feedback commands**, **84 prefix/state admissions**, plus nine exact replay endpoints. All nine complete repeated task paths are identical. Maximum recomputed geometric-metric difference 5.55e-17.
- Cross-host CPU feedback-error metadata differs by at most 2.78e-17 in seven rows; local and DGX recomputations both pass the original 1e-10 command tolerance. All other audited row fields match. No action, physical-state or task-success gate changed.
- Source/input inventories: stage 1 142/241; stage 2 144/297. Fifteen then sixteen earlier result hashes and 30 historical failure hashes remain unchanged. Both private export checksums pass and archives are safely extracted locally. 138 CPU unit tests and both worker/auditor plumbing fixtures pass; these fixtures run no physics or model inference.
- All 25 simulator slots and two experiment coordinators succeeded/terminal; one additional bounded CPU export job is checked in the closure receipt. Used GPUs 1/2 are idle at closure. Simulator-GPU job seconds: stage 1 1165.42, stage 2 634.08. No weights, training, physical actuation or publication.

The geometric proposer uses private mug/target poses for this diagnosis. Those fields are not legal future scorer inputs. Intended native execution equivalence remains a working assumption. This is development evidence on previously used states, not isolated prediction-quality attribution or a general success-rate estimate.

**Both allocations closed.** No more simulator/model jobs, gate sweep, retries, replacements or collection are allocated by these protocols. The prospective future comparison requires its own concrete source/input freeze before execution. Raw evidence and review media remain under local `outputs/placement_repair_2026-11-15` and `outputs/placement_release_2026-11-15`; DGX originals remain under `/raid/users_data/nsassy/World-Model-Decisions/outputs/`.
