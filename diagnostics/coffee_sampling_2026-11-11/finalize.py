"""Post-outcome report; the comparison and metric definitions remain frozen."""
import json,os
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_sampling import ORIGINS,STREAMS,summarize
base=ROOT/'outputs/coffee_sampling_followup_2026-11-11/sampling-01'
run=base/'mirror/sampling-01'
final=ROOT/'outputs/coffee_sampling_final_2026-11-11';final.mkdir(exist_ok=True)
follow=json.loads((base/'result.json').read_text());assert follow['status']=='completed'
r=json.loads((run/'result.json').read_text());s=r['summary']
a=json.loads((base/'independent-array-audit.json').read_text());assert a['audited'] and a['arrays_independently_checked'] and a['summary']==s
cached=json.loads((run/'cached-baseline.json').read_text())['branches']
choices=json.loads((run/'frozen-plans-and-selectors.json').read_text())
assert s==summarize(r['branches'],cached,choices['values'])
closing=json.loads((ROOT/'outputs/coffee_sampling_preview_2026-11-11/closing.json').read_text())
assert closing['selected_gpus_idle'] and all(j['state']=='succeeded' for j in closing['remote_jobs'].values())
state_audit=json.loads((ROOT/'outputs/coffee_sampling_preview_2026-11-11/independent-state-audit.json').read_text())
assert state_audit['recomputed_frozen_admissions']==36 and state_audit['all_match_recorded']
quality=json.loads((ROOT/'outputs/coffee_sampling_preview_2026-11-11/orientation-diagnostic-all.json').read_text())
modelcalls=r['model_calls'];times={p:sum(c['seconds'] for c in modelcalls if c['purpose']==p) for p in ('compatibility','alternative','continuation')}
report={'schema':'wmd.coffee-sampling-final.v1','summary':s,'source_commit':a['source_commit'],
 'new_full_task_trials':12,'cached_baseline_trials':12,'independent_development_origins':4,'endpoint_only_checks':4,
 'baseline_regeneration_exact':all(o['default_regeneration_exact'] for o in r['origins'].values()),
 'independent_recomputed_admissions':36,'independent_state_audit_sha256':sha256_file(ROOT/'outputs/coffee_sampling_preview_2026-11-11/independent-state-audit.json'),
 'all_four_endpoint_replays_admitted':all(o['endpoint_check']['development_admitted'] for o in r['technical_controls']),
 'all_four_endpoint_images_exact':all(o['endpoint_check']['strict_legal_equality'] for o in r['technical_controls']),
 'new_successes':s['new_successful'],'new_failures':s['new_failed'],'new_unknown':s['new_unknown'],
 'model_calls':len(modelcalls),'model_inference_seconds_by_purpose':times,
 'joint_denoising_steps_total':sum(c['denoising_steps'] for c in modelcalls),
 'coordinator_seconds':r['seconds'],'postdecision_source_commands_checked':a['postdecision_source_commands_checked'],
 'peak_model_allocated_bytes':max(c['peak_allocated_bytes'] for c in modelcalls),'closing':closing,
 'automated_visual_judge_calls':0,'new_weights_or_training':False,'post_outcome_orientation_diagnostic':quality,
 'primary_protocol_sha256':sha256_file(ROOT/'configs/coffee-sampling-2026-11-11.json'),
 'limitations':['Four inspected development origins, not an unseen-state validation.',
 'Five-step full-task baselines are archived, with fresh exact plan regeneration and endpoint transport checks; no new full600-action baseline trial.',
 'Twenty sampling steps jointly change actions, futures and value; observed effects do not isolate forecast quality.',
 'Orientation is a post-outcome diagnostic at first native completion, not a new success threshold; post-release settling/stability is unmeasured.',
 'The always-twenty strategy and pre-frozen native-value selection are ordinary controls; no new scorer is trained.',
 'Twenty-step proposal uses four times the denoising steps; testing5+20 uses25 vs5 steps per decision. Compute is not matched.',
 'Three fixed continuation streams are not calibrated population success probabilities. Bootstrap resamples four origins descriptively.',
 'Native simulator completion stays the utility; grasp, empty hand and visual quality are not substitutes.']}
(final/'report.json').write_text(json.dumps(report,indent=2)+'\n')
# Scientific outcome grid: show every continuation, no population error bars.
os.environ['MPLCONFIGDIR']=str(final/'mpl-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
fig,ax=plt.subplots(figsize=(10,4.3));fig.patch.set_facecolor('white')
for i,o in enumerate(ORIGINS):
 for group,step in enumerate(('5','20')):
  outcomes=s['origins'][str(o)]['candidate_outcomes'][step]
  for j,value in enumerate(outcomes):
   x=group*4+j
   ax.scatter(x,-i,s=580,color='#237a57' if value else '#dce1e6',edgecolor='white',linewidth=2)
   ax.text(x,-i,'S' if value else 'F',ha='center',va='center',color='white' if value else '#4a5663',weight='bold',fontsize=12)
 ax.text(7.2,-i,'Value rule: '+str(choices['native_selected'][str(o)])+' steps',va='center',fontsize=10)
ax.set_yticks([0,-1,-2,-3],[f'Start {o}' for o in ORIGINS]);ax.tick_params(axis='both',length=0,pad=10)
ax.set_xticks([0,1,2,4,5,6],list(STREAMS)*2)
ax.set_xlim(-.65,9.3);ax.set_ylim(-3.6,.9)
for spine in ax.spines.values():spine.set_visible(False)
ax.text(1,.6,'Standard plan (5 steps) — archived',ha='center',weight='bold',fontsize=11)
ax.text(5,.6,'New plan (20 steps)',ha='center',weight='bold',fontsize=11)
ax.set_xlabel('Fixed continuation seed',labelpad=10)
fig.suptitle('Recorded native task completion for every plan and continuation',x=.1,ha='left',fontsize=14,weight='bold')
fig.text(.1,.045,'S = native task success; F = no success by 600 commands. Four inspected starts; three continuations each.',fontsize=9,color='#4a5663')
fig.tight_layout(rect=(0,.09,1,.93));fig.savefig(final/'outcomes.png',dpi=170);fig.savefig(final/'outcomes.svg');plt.close(fig)
lines=['# Outcome-measured coffee plan comparison','',
 'Completed fixed 5-vs-20-step plan comparison. All 12 new task trials and four endpoint-only checks are audited. No visual judge was used.','',
 '| Start | Standard5, cached | Twenty20, new | Frozen native-value choice |',
 '|---|---:|---:|---:|']
for o in ORIGINS:
 x=s['origins'][str(o)];lines.append(f'|{o}|{sum(x["candidate_outcomes"]["5"])}/3|{sum(x["candidate_outcomes"]["20"])}/3|{x["native_selected"]} steps|')
lines += ['', '| Rule | Mean success on this fixed panel |','|---|---:|']
for name,key in [('Keep the standard first plan','first_mean'),('Always use the20-step plan','always_twenty_mean'),('Native-value argmax over5/20','native_mean'),('Uniform over the two plans','uniform_mean'),('Optimistic same-bank best','optimistic_same_bank_best'),('Leave-one-continuation-out','leave_one_seed_out_mean')]:
 lines.append(f'|{name}|{s[key]:.3f}|')
lines+=['','The same-bank best is optimistic and leave-one-stream-out is not held-out-state validation.','',
 f'New trials: {s["new_successful"]} success / {s["new_failed"]} failure / {s["new_unknown"]} unknown. Four development origins, not24 independent states.',
 f'Model calls: {len(modelcalls)}. Coordinator wall time: {r["seconds"]:.2f}s. All 21 GPU workers, coordinator and export are terminal; selected GPUs idle at closing.',
 '', '## Limits','']+['- '+x for x in report['limitations']]
lines+=['','## Orientation diagnostic','', 'The angle is measured from the recorded object quaternion relative to its initial upright pose, at the stopping point. It does not redefine success or establish post-release stability.','', '| Start | Native-positive5-step tilt range (degrees) | Native-positive20-step tilt range (degrees) |','|---|---:|---:|']
for o in ORIGINS:
 ranges=[]
 for profile in ('standard5','twenty20'):
  angles=[x['final_tilt_degrees_relative_initial_upright'] for x in quality['rows'] if x['origin']==o and x['profile']==profile and x['native_success']]
  ranges.append(f'{min(angles):.1f}–{max(angles):.1f}' if angles else 'No native-positive trial')
 lines.append(f'|{o}|{ranges[0]}|{ranges[1]}|')
(final/'README.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({'summary':s,'final_directory':str(final)},indent=2))
