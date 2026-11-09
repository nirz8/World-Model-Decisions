# Completed CoffeeSetupMug qualification,9 November2026

All eight authorized native-distribution episodes finished and passed the independent audit: **five successes, three failures, zero unknown/invalid episodes**. The task can succeed on this setup and exposes visible missed-grasp cases under ordinary16-command feedback. This qualifies it for designing the next bounded comparison; it does not yet establish that a different choice from the same state would succeed or that a better world model/judge would help.

| Environment seed | Layout/style | Native outcome | Executed commands | First both-finger contact proxy | Peak height above start,cm |
| --- | --- | --- | --- | --- | --- |
| 210 | 1/1 | Failure at limit | 600 | none | 0.51 |
| 211 | 1/1 | Failure at limit | 600 | none | 0.76 |
| 212 | 1/1 | Success | 242 | 110 | 9.67 |
| 213 | 1/1 | Failure at limit | 600 | none | 0.16 |
| 214 | 2/2 | Success | 250 | 116 | 11.76 |
| 215 | 2/2 | Success | 260 | 117 | 12.95 |
| 216 | 2/2 | Success | 292 | 129 | 10.09 |
| 217 | 2/2 | Success | 261 | 121 | 9.43 |

The three failures are all in scene1/1: no command records both fingerpad groups touching the mug, and the mug rises at most0.76cm. It never enters the native placement tolerance. Actual filmstrips show the mug remaining on the counter while the hand moves away or attempts again. Contact is a proxy rather than proof of a stable grasp; the joint image/height/contact evidence supports a missed-grasp diagnosis. The five successes lift the mug9.43–12.95cm, enter the placement tolerance and withdraw the hand. No lifted-then-dropped terminal failure was observed in these eight episodes. Scene1/1 succeeds1/4; scene2/2 succeeds4/4. Scene, fixture, object and starting-pose effects are confounded; this is not a general failure rate or a causal diagnosis of those factors.

## Execution and checks

Frozen source`cf8e2a81b3616d1102f7c0e354c5971e9b62083e`, [protocol](../../configs/coffee-qualification-2026-11-09.json), [design and authorization](../../docs/COFFEE_QUALIFICATION_2026-11-09.md). Coordinator`coffee-qualification-20261109-01` completed20:25:15 UTC (22:25:15 Jerusalem),2859.20s,199/304 model queries. Local read-only follower`coffee-follow-20261109-01` completed its audit, integrity-checked transfer and independent array analysis. All16 workers are cleanly terminal; both selected GPUs returned to0MiB/0% with no listed compute process.58 CPU tests passed before launch. No retries, replacement starts, additional candidates, fallback tasks or training were run.

Independent checks verify all3,105 actual commands against the saved full32-row proposals, all207 legal camera/proprio boundaries against source-state hashes,20Hz timing from the recorded reset clock, current-input conditioning/seed, native task predicates and stopping at first success or600 actions. The last execution at the task limit is8 commands. Both scenes pass runtime preflight with the cached instruction, native224 cameras,12-dimensional environment action contract,20Hz and the unchanged sampler. All eight initial legal-hash sets and initial physical qpos vectors differ exactly; no claim of wide distribution coverage follows.

All207 source-inventoried private reference states were preserved compressed:248,577,832 bytes, within the12GiB cap. Their file identities and compression round trips passed on DGX. Runtime scene XML is preserved separately. This supports future reconstruction checks, not arbitrary-state restoration qualification. Private state/labels are outside model mounts and requests. The task's native outcome is XY<4cm/Z difference<10cm and hand distance>25cm; no added uprightness/stability rule was used.

## Visual inspection and next decision

Actual three-camera filmstrips for all eight episodes and the full per-command trace plot were inspected. Boundary pictures nearest events may be up to one execution interval away and are labeled as saved boundaries. GIFs retain all recorded legal boundaries; they are not20Hz videos. The source images remain unmodified apart from native orientation for display. These are disclosed-outcome analyst illustrations, not blinded human or automated visual-judge ratings.

[Successful actual sequence212](../../outputs/coffee_final_2026-11-09/coffee-01/e212-actual.gif), [failed actual sequence210](../../outputs/coffee_final_2026-11-09/coffee-01/e210-actual.gif), [all task traces](../../outputs/coffee_final_2026-11-09/coffee-01/task-traces.png). Full raw mirror and independent analysis:`outputs/coffee_followup_2026-11-09/coffee-01`; large private references remain on DGX.

The next research design should freeze a small same-state comparison around the grasp attempt, check whether alternative plans produce different outcomes, and align each predicted future with the exact action sequence executed. Preserve successful cases as controls.32-step nominal future images are not matched predictions of the actual16-step feedback rollout collected here. No forecast-error/scorer ranking comparison, improvement method or repair was evaluated. No next branching campaign is allocated by this completed qualification.

Small evidence: [completed audit and artifact identities](evidence/completed-qualification.json), [terminal health, initial-state identities and preserved-bank hashes](evidence/terminal-status.json). All completed78-,36- and24-trial bank result hashes were checked unchanged. No human blind or automated visual-judge numerical ratings were produced.
