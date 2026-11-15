"""Write a concise measured report from independent local terminal analysis."""
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def read(p):return json.loads(Path(p).read_text())
def main():
    base=ROOT/'outputs/placement_repair_2026-11-15';r=read(base/'analysis.json');s=r['summary'];d=Path(__file__).parent;ev=d/'evidence';ev.mkdir(exist_ok=True)
    audits={stage:read(ROOT/f'outputs/placement_{stage}_2026-11-15/mirror/audit.json') for stage in ('repair','release')}
    for stage in audits:
        mirror=ROOT/f'outputs/placement_{stage}_2026-11-15/mirror'
        shutil.copyfile(mirror/'audit.json',ev/(stage+'-terminal-audit.json'))
        shutil.copyfile(ROOT/f'outputs/placement_{stage}_2026-11-15/download/manifest.json',ev/(stage+'-export-manifest.json'))
        shutil.copyfile(mirror/'run/allocation.json',ev/(stage+'-allocation.json'))
        shutil.copyfile(mirror/'run/input/protocol.json',ev/(stage+'-protocol.json'))
    shutil.copyfile(base/'analysis.json',ev/'analysis.json')
    shutil.copyfile(base/'failure-detail.json',ev/'failure-detail.json')
    shutil.copyfile(base/'closure-01.json',ev/'closure.json')
    for n in ('outcomes.png','working-plan-final.png'):shutil.copyfile(base/'review'/n,ev/n)
    def yn(v):return 'yes' if v else 'no'
    table='\n'.join(f"| {p['origin']} | {'rim' if p['grasp']=='body_target' else 'handle'} | 0/3 | {yn(p['precise_gate']['success'])} | {yn(p['hover_gate']['success'])} | {p['hover_gate']['final_tilt_degrees']:.2f}° | {yn(p['hover_gate']['secondary_usable_reference'])} |" for p in r['panel'])
    changed='; '.join(str(o)+' '+('rim' if g=='body_target' else 'handle') for o,g in s['native_failure_to_success_cells'])
    text=f'''# Post-pickup diagnosis and complete reference plans — 15 November 2026

**Working full-task plans obtained.** The changed release controller completes **{s['stage2_unique_successes']}/8 existing origin/grasp cells**, including **{s['stage2_usable_references']}/8 upright, steady reference placements**. The previous learned continuation completed0/24 targeted-grasp trials. The first geometric controller completed{s['stage1_unique_successes']}/8 cells. These are four development origins with two grasps each, not eight independent scenes or a held-out success rate.

[Review all final pictures and a complete saved-snapshot sequence](../../outputs/placement_repair_2026-11-15/review/comparison.html). [Exact audit and analysis](evidence/analysis.json).

![One complete upright reference](evidence/working-plan-final.png)

## Simple explanation

Pickup was working. The learned continuation then opened outside the placement area in23 of24 saved targeted-grasp runs;22 never entered it. Successful original219 controls opened inside it. This is direct behavioral evidence, not proof that one internal model defect caused all failures.

We tested an explicit sequence: hold the mug, lift enough to clear the tray, carry it toward the dispenser, lower it, release, then withdraw. Our first release condition was too precise for most fixed grasps, and the controller kept holding. Several held mugs contacted the machine while position error persisted. This supports a clearance/contact limitation; the exact colliding robot/fixture component was not localized.

A separately frozen test changed only the release condition so a well-positioned mug could settle onto the tray after opening. It converted **{changed}** from failure to success. All eight comparisons have identical first384 commands and385 logged task frames, and the384 physics/nonimage/proprio/image admissions pass. The changed release condition is sufficient in these two cells. It is not a universal fix:219 rim opens and tips to78.07°, and three other cells remain closed. All failures are retained. In219 rim, tilt exceeds10° and XY leaves the native region at439, during stationary opening; scheduled hand lift starts460 and withdrawal492. Thus the placement begins going wrong before withdrawal. [Saved timing detail](evidence/failure-detail.json).

The released learned-policy continuation generates one joint action/future/value proposal and executes its first16 actions at each feedback boundary; it does not run a candidate-selection veto based on the value. See the frozen execution source in `scripts/run_grasp_completion.py`. We have not established that the policy recognized these actions as failures and deliberately chose them anyway. Handoff distribution shift from our targeted grasps and later geometry/coordination remain plausible mechanisms.

## Results with the unchanged task rule

| Origin | Grasp | Learned continuation | Precise release gate | Hover release gate | Final hover tilt | Separate usable reference |
|---|---|---:|---|---|---:|---|
{table}

Learned-continuation counts reuse three completed streams195/196/197 per cell. The new controllers are deterministic: one first execution per cell, eight exact replays in stage1 and one predeclared218-rim exact replay in stage2. Do not count these replays as independent trials. Stage1 has{audits['repair']['successes']}/16 native-positive executions; stage2 has{audits['release']['successes']}/9. Zero unknown/invalids or replacement slots.

Native utility stays the first original `CoffeeSetupMug` success by600 total commands: XY distance<40mm, absoluteZ distance<100mm and hand distance>250mm. All96 prefix and96 grasp commands count. Success stops on its first occurrence. No utility threshold was relaxed.

A useful upright reference is a separate diagnostic frozen before stage2: native success, terminal tilt<=10°, machine contact, no counter contact and last8 mug-position span<=2mm. **220 handle remains native-positive and fails this quality screen** at15.28°. It is not relabeled as a native failure.218 rim,219 handle and221 handle provide the usable references. Stability is measured over the recorded final window, not an unrun long-term test after the simulator stops.

![Paired controller outcomes](evidence/outcomes.png)

Across this development bank, always-handle obtains3/4 native successes, always-rim1/4 and an outcome-informed bank ceiling4/4. This ceiling is hindsight, not a deployable selector. For upright/steady references the bank ceiling is3/4;220 still lacks one. The learned model and its weights were not repaired by supplying privileged geometric commands.

## What this enables for the research question

There are now real successful and unsuccessful action alternatives. The next comparison can focus on the release decision at a common held-mug state: two fixed32-command plans, their own matched predicted/actual endpoints, and one identical withdrawal continuation. This avoids calling a whole multi-stage controller one32-command Cosmos forecast. The pinned PandaGripper source confirms zero gripper commands preserve its opening accumulator, which can keep that continuation identical across branches.

[Concrete prospective comparison design](../../docs/POST_PICKUP_COMPARISON_NEXT_2026-11-15.md). It includes an opening-rule baseline, scorer uncertainty and an actual-legal-endpoint evidence ceiling with a codec control. The opening rule can solve a deliberately simple control: this is a qualification comparison, not a proposed novel method. No new forecast or value calls were made here, and no prediction-quality or selection benefit has been measured. The old policy's joint32-action future is not automatically action-matched to its realized32-step trajectory when feedback replaces its last16 commands.

## Protocol, provenance and audit

- [Stage1 frozen protocol](../../docs/PLACEMENT_REPAIR_2026-11-15.md), source `{audits['repair']['source_commit']}`:16 simulator jobs,240s each maximum,4500s coordinator; no model/judge calls. Complete in {audits['repair']['coordinator_seconds']:.2f}s.
- [Stage2 frozen protocol](../../docs/PLACEMENT_RELEASE_2026-11-15.md), source `{audits['release']['source_commit']}`:9 simulator jobs,240s each maximum,2500s coordinator; no new origins, models or judges. Complete in {audits['release']['coordinator_seconds']:.2f}s. Both protocols were committed before their outcomes; stage2 began only after stage1 closure.
- Existing218–221 scene1/1, reset plus exact96 prefix and96 recorded rim/handle grasp; fresh idle locked GPU1 per job. Official simulator/controller gains, fixed-body commands,20Hz and600-command task horizon unchanged. No arbitrary state restoration.
- [Stage1 terminal audit](evidence/repair-terminal-audit.json) and [stage2 terminal audit](evidence/release-terminal-audit.json) independently verify source arrays, native positions/clock/predicates, feedback-frame math, compressed state hashes, legal observations, job provenance and finite storage/time limits. Historical source versions are preserved as exact Git objects when the second checkout updates the release-gate hook.
- Local re-audit checks **{r['local_independent_audit']['commands_checked']:,} source-array commands**, **{r['local_independent_audit']['geometry_frames']:,} geometric native predicates**, **{r['local_independent_audit']['feedback_commands_recomputed']:,} feedback commands**, **{r['local_independent_audit']['admissions_recomputed']} prefix/state admissions**, plus nine exact replay endpoints. All nine complete repeated task paths are identical. Maximum recomputed geometric-metric difference {r['local_independent_audit']['maximum_geometry_metric_error']:.3g}.
- Cross-host CPU feedback-error metadata differs by at most2.78e-17 in seven rows; local and DGX recomputations both pass the original1e-10 command tolerance. All other audited row fields match. No action, physical-state or task-success gate changed.
- Source/input inventories: stage1 {audits['repair']['source_hashes_checked']}/{audits['repair']['input_hashes_checked']}; stage2 {audits['release']['source_hashes_checked']}/{audits['release']['input_hashes_checked']}. Fifteen then sixteen earlier result hashes and30 historical failure hashes remain unchanged. Both private export checksums pass and archives are safely extracted locally.138 CPU unit tests and both worker/auditor plumbing fixtures pass; these fixtures run no physics or model inference.
- All25 simulator slots and two experiment coordinators succeeded/terminal; one additional bounded CPU export job is checked in the closure receipt. Used GPUs1/2 are idle at closure. Simulator-GPU job seconds: stage1 {audits['repair']['simulator_gpu_job_seconds']:.2f}, stage2 {audits['release']['simulator_gpu_job_seconds']:.2f}. No weights, training, physical actuation or publication.

The geometric proposer uses private mug/target poses for this diagnosis. Those fields are not legal future scorer inputs. Intended native execution equivalence remains a working assumption. This is development evidence on previously used states, not isolated prediction-quality attribution or a general success-rate estimate.

**Both allocations closed.** No more simulator/model jobs, gate sweep, retries, replacements or collection are allocated by these protocols. The prospective future comparison requires its own concrete source/input freeze before execution. Raw evidence and review media remain under local `outputs/placement_repair_2026-11-15` and `outputs/placement_release_2026-11-15`; DGX originals remain under `/raid/users_data/nsassy/World-Model-Decisions/outputs/`.
'''
    text=text.replace('completed'+str(s['stage1_unique_successes'])+'/8','completed '+str(s['stage1_unique_successes'])+'/8')
    for a,b in {'completed0/24':'completed 0/24','in23 of24':'in 23 of 24',';22 never':'; 22 never','original219':'original 219','first384':'first 384','and385':'and 385','the384':'the 384','these two cells. It':'these two cells. It','in219 rim':'in 219 rim','In219 rim':'In 219 rim','exceeds10':'exceeds 10','at439':'at 439','starts460':'starts 460','withdrawal492':'withdrawal 492','first16':'first 16','by600':'by 600','All96':'All 96','and96':'and 96','streams195':'streams 195','over the last8':'over the last 8','at15.28':'at 15.28','reference placements. The':'reference placements. The','221 handle provide':'221 handle provide','obtains3/4':'obtains 3/4','always-rim1/4':'always-rim 1/4','ceiling4/4':'ceiling 4/4','is3/4':'is 3/4',';220 still':'; 220 still','state: two fixed32':'state: two fixed 32','complete32':'complete 32','one32':'one 32','joint32':'joint 32','its last16':'its last 16','slice32':'slice 32','both32':'both 32','existing218':'existing 218','source/input freeze before':'source/input freeze before','stage1 has':'stage 1 has','stage2 has':'stage 2 has','Stage1 has':'Stage 1 has','stage1 and':'stage 1 and','in stage2':'in stage 2','in stage1':'in stage 1','before stage2':'before stage 2','per cell. The':'per cell. The','last8':'last 8','per cell, eight':'per cell, eight','predeclared218':'predeclared 218','by at most2.78':'by at most 2.78','original1e-10':'original 1e-10','and30':'and 30','unchanged.138':'unchanged. 138','All25':'All 25','Used GPUs1/2':'Used GPUs 1/2','and600':'and 600','fixed-body commands,20Hz':'fixed-body commands, 20Hz','jobs,240s':'jobs, 240s'}.items():text=text.replace(a,b)
    for before,after in {':219':': 219','to78':'to 78','has4/16':'has 4/16','has5/9':'has 5/9','failure.218':'failure. 218','rim,219':'rim, 219','and221':'and 221','realized32':'realized 32','`:16':'`: 16','`:9':'`: 9','maximum,4500':'maximum, 4500','maximum,2500':'maximum, 2500','Existing218':'Existing 218','scene1/1':'scene 1/1','exact96':'exact 96','locked GPU1':'locked GPU 1','locally.138':'locally. 138','Stage1':'Stage 1','Stage2':'Stage 2','stage1 ':'stage 1 ','stage2 ':'stage 2 '}.items():text=text.replace(before,after)
    (d/'README.md').write_text(text);print(json.dumps({'report':str(d/'README.md'),'summary':s,'versioned_evidence_files':len(list(ev.iterdir()))}))
if __name__=='__main__':main()
