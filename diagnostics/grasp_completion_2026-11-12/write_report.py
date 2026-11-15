"""Save small completed evidence and a factual full-task comparison report."""
import json,shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'outputs/grasp_completion_2026-11-12/mirror';DEST=ROOT/'diagnostics/grasp_completion_2026-11-12'
def read(p):return json.loads(p.read_text())
def main():
    a=read(BASE/'audit.json');x=read(BASE/'analysis.json');assert a['status']==x['status']=='completed'
    notes=read(BASE/'inspection-and-checks.json');assert notes['actual_final_cases_inspected']==48
    r=read(BASE/'full-01/result.json');s=a['summary'];totals=s['fixed_plan_successes'];manifest=read(BASE.parent/'export-manifest.json')
    evidence=DEST/'evidence';evidence.mkdir()
    for source,name in [('audit.json','terminal-audit.json'),('analysis.json','final-report.json'),('allocation.json','allocation.json'),
                        ('inspection-and-checks.json','inspection-and-checks.json'),('full-01/input/protocol.json','protocol.json'),('comparison.png','comparison.png')]:shutil.copyfile(BASE/source,evidence/name)
    shutil.copyfile(BASE.parent/'export-manifest.json',evidence/'export-manifest.json')
    names=('original','base_hold','body_target','handle_target');labels={'original':'Ordinary original (cached)','base_hold':'Original + hold','body_target':'Rim target','handle_target':'Handle target'}
    table='\n'.join('| '+o+' | '+' | '.join(str(sum(v['outcomes'][p]))+'/3' for p in names)+' |' for o,v in s['origins'].items())
    streamtable='\n'.join('| '+str(o)+' | '+labels[p]+' | '+' | '.join(('yes' if z['success'] else 'no')+f' ({z["actions"]})' for z in sorted([z for z in x['rows'] if z['origin']==o and z['plan']==p],key=lambda z:z['continuation_seed']))+' |' for o in (218,219,220,221) for p in names)
    contrasttable='\n'.join('| '+labels[c['plan']]+' | '+labels[c['reference']]+' | '+f"{c['wins']}/{c['losses']}/{c['ties']}"+' | '+f"{100*c['origin_clustered_paired_difference']['mean_difference']:+.1f} pp"+' | '+str([round(100*z,1) for z in c['origin_clustered_paired_difference']['interval95']])+' |' for c in s['contrasts'])
    diag=[]
    for p in ('body_target','handle_target'):
        rr=[z for z in x['rows'] if z['plan']==p];failed=[z for z in rr if not z['success']]
        held=sum(z['diagnostic']['handoff_both_finger_contact'] is True for z in rr)
        quick=sum(z['diagnostic']['first_no_both_finger_contact_after_handoff'] is not None and z['diagnostic']['first_no_both_finger_contact_after_handoff']<=208 for z in failed)
        never=sum(z['diagnostic']['first_entered_native_placement_region'] is None for z in failed)
        reached=sum(z['diagnostic']['first_entered_native_placement_region'] is not None for z in failed)
        diag.append(f'| {labels[p]} | {held}/12 | {len(failed)} | {quick} | {never} | {reached} |')
    better=[labels[p] for p in ('body_target','handle_target') if totals[p]>totals['original']]
    lead=('**The targeted grasps do not improve full-task completion over the ordinary original in this four-start bank.**' if not better else '**'+', '.join(better)+' give higher observed completion than the ordinary original in this four-start bank.**')
    done=datetime.fromisoformat(a['jobs']['grasp-completion01-coordinator']['finished_at']);local=done.astimezone(ZoneInfo('Asia/Jerusalem'))
    gpu_note='Selected GPUs1/2 are idle at the terminal audit.' if a['selected_gpus_idle'] else 'The terminal GPU snapshot is retained in the audit; no other workload is stopped.'
    text=f'''# Completed rim/handle full-task continuation comparison

{lead}
Ordinary original completes {totals['original']}/12, equal-time original+hold
{totals['base_hold']}/12, rim {totals['body_target']}/12 and handle
{totals['handle_target']}/12. All36 new trials and12 cached references are valid,
with no unknowns, invalids, retries or replacement cases. The short-grasp
success result remains preserved; it is separate from eventual completion.

[Frozen protocol](../../docs/GRASP_COMPLETION_2026-11-12.md),
[execution snapshot](evidence/protocol.json), [independent audit](evidence/terminal-audit.json),
[full analysis](evidence/final-report.json),
[actual-picture inspection](evidence/inspection-and-checks.json),
[source/input inventory](evidence/allocation.json).

![Native task completion comparison](evidence/comparison.png)

## Native completion results

Each cell is successes among continuation seeds195/196/197; seeds share one
origin and are not three independent initial states. All four origins remain.

| Start | Ordinary original | Original + hold | Rim target | Handle target |
|---|---|---|---|---|
{table}
| Total | {totals['original']}/12 | {totals['base_hold']}/12 | {totals['body_target']}/12 | {totals['handle_target']}/12 |

Per-stream outcomes below include the exact stopping action index in parentheses.
A no is a measured native failure at600; every yes stops at first native success.

| Start | Plan | Seed195 | Seed196 | Seed197 |
|---|---|---|---|---|
{streamtable}

| Plan | Reference | Paired wins/losses/ties | Mean difference | Origin-bootstrap95% interval (pp) |
|---|---|---|---|---|
{contrasttable}

Intervals resample the four originating states, preserving correlated seeds and
candidates. They are conditional descriptive intervals for a small, previously
inspected development bank; they do not establish population equivalence,
robustness or held-out generalization.

## What ran

The user authorized the full task after both explicit grasps rescued the three
missed short-grasp states. Reuse exact96-command prefixes and frozen96-command
arrays from the prior successful calibration. At192, admit reset/96/endpoint
state and images against the archived plan references. Continue with the same
installed BF16 Cosmos Torch reference, five joint denoising steps and16 actions
per32-action proposal, the same fixed continuation seed reset at each query.
Every scripted action counts toward the unchanged600-action native budget;
there is no extra time for targeting. The final remainder is8 actions.

The ordinary original reference executes32 actions after96 and resumes feedback
at128; its12 completed outcomes are reused, not rerun. The new original+64-hold
control instead resumes at192, matching both scripted grasp durations. Report
both comparisons: the hold control must not silently replace the original.

The grasp proposer uses privileged simulator geometry. Its exact arrays are
supplied diagnostic alternatives; the continuation model receives only legal
RGB/proprio and the canonical instruction. No object pose/contact/outcome truth
enters it. No grasp point, orientation, duration, controller gain, seed or task
utility was tuned after outcomes. No new states, weights, training or generic
visual judges were used.

## Where later failures occur

All24 targeted trials reproduce the short-grasp result at192:8/8 final
finger contacts, no counter contact and43.64–59.62mm mug lift from96.
The later task outcome is therefore distinct from failure to pick the mug up.

The following are factual trace diagnostics; none replaces native completion.
"Lost contact" refers specifically to the native both-finger contact proxy.
It alone does not prove release or a dropped object. Actual views and object/
fixture/hand measurements must support any physical interpretation.

| Plan | Contact at192 | Native failures | Failed: first contact loss by208 | Failed: never in placement region | Failed: reached region without completion |
|---|---|---|---|---|---|
{chr(10).join(diag)}

Two targeted trials briefly enter the native placement region without
completing the simultaneous hand-withdrawal condition:220 rim seed195 and221
handle seed197. The latter ends with the hand55.86cm away and the mug centre
42.196mm from the target,2.196mm beyond the frozen40mm XY limit. Its final
height is inside the native bound and machine contact is true. This is a
near miss, not a claim of continued holding. The original native label remains
false; no spatial tolerance is relaxed to improve the score.

The analysis preserves per-command object/hand distances, fixture contacts,
first placement-region entry, final facts and terminal tilt as a separate quality
diagnostic. Under the unchanged native rule, region entry requires XY<4cm and
absolute Z<10cm; completion also requires the hand>25cm away. A tilted native
positive stays positive; tilt never retrospectively changes utility. See the
inspection notes for physical observations and their limits.

## Audit and cost

Execution source `{a['source_commit']}`. Coordinator finishes
{done.isoformat()} UTC, {local.strftime('%Y-%m-%d %H:%M:%S %Z')} local.
All49 registered jobs succeed and terminate:36 simulators,12 model phases and
one coordinator. {gpu_note}

- {a['new_commands_checked']:,} new commands and {a['cached_commands_checked']:,} archived commands
  independently match source arrays and unchanged native success/timing telemetry.
- Local NumPy independently checks {x['all_source_commands_recomputed']:,} command slices and
  {x['native_frames_from_positions_recomputed']:,} native predicates directly from recorded
  object/target/hand positions; maximum distance discrepancy
  {x['maximum_task_distance_recompute_error']:.3g}m.
- {a['admissions_recomputed']} reset/96/192 state-image admissions are recomputed under unchanged
  tolerances; private/proprio/physics and image differences are retained explicitly.
- All {a['continuation_queries']} continuation query/input/output/seed links and first16/final8
  command slices are audited; no privileged reference bind reaches the model.
- {a['source_hashes_verified']} source and {a['input_hashes_verified']} input hashes pass, with14 earlier-result
  and30 preserved-failure hashes unchanged.
- {a['reference_storage_bytes']:,} compressed private reference bytes pass file/decompression checks.
- Model-GPU jobs total {a['model_gpu_job_seconds']:.2f}s <=21600s, simulator-GPU jobs
  {a['simulator_gpu_job_seconds']:.2f}s <=25200s; overlapping roles make these aggregate job times,
  not elapsed wall time. Coordinator {a['coordinator_seconds']:.2f}s <=18000s.
- Before launch,128 CPU unit tests,13 candidate-contract diagnostics and the
  CPU600-command/26-receipt worker/auditor fixture pass. The fixture uses no physics/model.

[Private export manifest](evidence/export-manifest.json): {manifest['bytes']:,} bytes,
{manifest['files']} regular files, SHA256 `{manifest['sha256']}`. Hash and size
are verified before safe extraction. Raw arrays, states and actual images stay
private/ignored in `outputs/grasp_completion_2026-11-12/mirror` and on DGX.

## Meaning and limits

The best observed per-start plan mean in this retained bank is
{100*x["observed_bank_best_mean"]:.1f}%; utility-informative origins are
{x["utility_informative_origins"]}. This is an analyst hindsight description of
the saved outcomes, not a deployable selector or a population bound.

This compares eventual outcomes of supplied grasp alternatives plus the same
continuation policy. A better initial grasp can still be undone by subsequent
actions. The experiment does not isolate target location from wrist orientation,
path, timing or handoff distribution. It does not establish a deployable proposer
or an improvement in the learned predictor, and it does not compare future-based
plan selection. Intended native equivalence of the installed reference profile remains a
working assumption; this batch does not qualify it. The96-command scripts are
outside the native32-command forecast contract; any later forecast/action/continuation comparison needs an explicit,
matched design and separate allocation. All joint continuation outputs remain
archived; no separate forecast or scoring experiment was run.

This allocation is closed. No further model/simulator calls, tuning, retries,
replacements, new states or campaign are allocated by this report. Earlier banks
and every old setup failure remain preserved.
'''
    (DEST/'README.md').write_text(text)
    print(json.dumps({'report_written':True,'totals':totals,'finished_local':local.isoformat()}))
if __name__=='__main__':main()
