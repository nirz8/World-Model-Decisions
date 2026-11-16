"""Fresh and pooled replication grades, with pre-frozen legal history references."""
import gzip,importlib.util,json,math,sys
from datetime import datetime
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.comparison import admit_start
from wmd.observation_bundle import read_bundle,IMAGES
from wmd.targeted_grasp import pose_command
from wmd.release_tracking_reference import select
from wmd.mug_release_analysis import summarize
from wmd.mug_release_varied import PLANS
BASE=ROOT/'outputs/mug_release_replication_2026-11-16';M=BASE/'mirror';D=ROOT/'diagnostics/mug_release_replication_2026-11-16/evidence'
def read(p):return json.loads(p.read_text())
def lines(p):return [json.loads(s) for s in p.read_text().splitlines()]
def private(p):
 with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
 return s,read(p/'initial-physics.json')
module=importlib.util.spec_from_file_location('common_release_audit',ROOT/'scripts/audit_mug_release_varied.py');common=importlib.util.module_from_spec(module);module.loader.exec_module(common)
common.audit('replication');r=read(D/'final-report.json');cfg=read(BASE/'input/protocol.json');closing=read(M/'closing.json')
# Independently verify the clear-space control without counting it as a task outcome.
folder=M/'artifacts/mr05-motion-control';control=read(folder/'control-result.json');a=lines(folder/'steps.jsonl');t=lines(folder/'control-trace.jsonl');assert control['completed'] and len(a)==272 and len(t)==273
reference=ROOT/'outputs/mug_release_native_reach_2026-11-16/mirror/artifacts/mr04-e222-prefix'
with np.load(reference/'commands.npz',allow_pickle=False) as z:source=z['actions'][:96]
np.testing.assert_array_equal([x['actual_action'][:7] for x in a[:96]],source)
maxdiff=0.
for i,x in enumerate(a):
 assert x['index']==i+1 and t[i+1]['index']==i+1 and x['actual_action'][7:]==[0.,0.,0.,0.,-1.] and not x['success']
 if i:
  assert x['step']==a[0]['step']+i and abs(x['sim_time']-a[0]['sim_time']-i/20)<1e-8
 if i>=96:
  b=x['before'];y=pose_command(x['target'],x['orientation'],b['hand'],b['rotation'],b['controller_rotation'],x['actual_action'][6]);y[:6]=np.clip(y[:6],-.3,.3)
  maxdiff=max(maxdiff,float(np.max(np.abs(y-x['actual_action'][:7]))));np.testing.assert_allclose(y,x['actual_action'][:7],rtol=0,atol=1e-12)
for c in control['checks']:
 x=a[c['index']-1];state=t[c['index']];err=math.dist(state['hand'],x['target']);angle=math.degrees(Rotation.from_matrix(np.array(x['orientation'])@np.array(state['rotation']).T).magnitude())
 np.testing.assert_allclose([err,angle],[c['error_m'],c['angle_deg']],rtol=0,atol=1e-12)
 assert c['pass']==(err<=.003 and angle<=3 and not state['finger_contact'] and state['hand_mug_distance']>=.08)
assert control['free_space_gate_pass']==all(x['pass'] for x in control['checks'])
for index in (0,96):
 old,op=private(reference/'states'/str(index));new,np_=private(folder/('state'+str(index)));delta=control['admissions'][str(index)]['image_comparison'];checked=admit_start(old,op,new,np_,delta,cfg)
 assert checked==control['admissions'][str(index)] and checked['development_admitted']
# Original grade is retained as history; this fresh protocol has a separately frozen gate.
old=read(ROOT/'diagnostics/mug_release_native_reach_2026-11-16/evidence/final-report.json');primary=[x for x in r['rows'] if not x['repeat']];previous=[x for x in old['rows'] if not x['repeat']]
combined=previous+primary;origins=sorted({x['origin'] for x in combined});assert len(origins)==16
pooled=summarize(combined,origins,cfg)
def contrast(panel):
 c=panel['held_release_origins'];actual={x['origin']:x for x in c['actual64_future']['choices']};geometry={x['origin']:x for x in c['privileged_current_geometry']['choices']}
 wins=[o for o in actual if actual[o]['success'] and not geometry[o]['success']];losses=[o for o in actual if not actual[o]['success'] and geometry[o]['success']]
 return {'future_over_geometry_rescues':wins,'future_over_geometry_harms':losses,'net_gain':len(wins)-len(losses)}
fresh=contrast(r['panel']);pooled_effect=contrast(pooled);held=r['panel']['held_release_origins'];ph=pooled['held_release_origins']
checks={'free_space_control':control['free_space_gate_pass'],'held_origins':held['states']>=6,'fresh_independent_future_effect':len(fresh['future_over_geometry_rescues'])>=1 and fresh['net_gain']>=1,
 'two_pooled_future_effect_origins':len(pooled_effect['future_over_geometry_rescues'])>=2,'pooled_fixed_headroom':ph['rescues_above_best_fixed']>=2 and len(set(ph['rescue_origins']))>=2,
 'pooled_actual_future_readout_gain':ph['actual64_future']['states']==ph['states'] and ph['actual64_future']['successes']-ph['best_fixed_successes']>=2}
# Baselines were fixed on old development cases; never refit on fresh outcomes.
tracking=read(M/'tracking-reference-freeze.json');contact=read(M/'current-contact-baseline-freeze.json');assert tracking['fresh_release_artifacts_at_freeze']==contact['fresh_release_artifacts_at_freeze']==0
first_branch=min(datetime.fromisoformat(x['finished_at']) for n,x in closing['jobs'].items() if '-r0' in n)
assert datetime.fromisoformat(tracking['frozen_utc'])<first_branch and datetime.fromisoformat(contact['frozen_utc'])<first_branch
choices=[];lookup={(x['origin'],x['plan']):x for x in primary}
for origin in range(230,238):
 p=M/'artifacts'/f'mr05-e{origin}-prefix';steps=lines(p/'steps.jsonl');task=lines(p/'task-trace.jsonl');positions=[read_bundle(p/'observations'/str(i))[0]['robot0_eef_pos'].tolist() for i in (368,376,384)]
 prediction=select([x['actual_action'][:7] for x in steps[368:384]],positions);choice=prediction['plan']
 geometry={plan:lookup[origin,plan]['static_geometry_score'] for plan in PLANS};contact_choice='lower15' if task[384]['coffee_machine_contact'] else max(PLANS,key=geometry.__getitem__)
 choices.append({'origin':origin,'held':lookup[origin,choice]['held'],**prediction,'success':lookup[origin,choice]['success'],'current_contact_choice':contact_choice,'current_contact_success':lookup[origin,contact_choice]['success']})
tracking_success=sum(x['success'] for x in choices);contact_success=sum(x['current_contact_success'] for x in choices);ceiling=r['panel']['all_complete_origins']['ceiling_successes']
rep_pass=all(checks.values());baseline_headroom=tracking_success<ceiling
r['legacy_branch_attainment_grade']=r['learning_gate_pass'];r['replication_checks']=checks;r['replication_gate_pass']=rep_pass;r['fresh_effect']=fresh;r['pooled_effect']=pooled_effect;r['pooled_panel']=pooled
r['free_space_control']={'checks':control['checks'],'commands_audited':len(a),'controller_max_abs':maxdiff,'admissions':2,'image_audit_limit':'Current control RGB arrays were not persisted; recorded deltas plus private/proprio/physics admission are checked. Research branches retain independent full RGB checks.'}
r['frozen_references']={'tracking':tracking,'current_contact':contact,'fresh_choices':choices,'tracking_successes':tracking_success,'current_contact_successes':contact_success,'states':8,'ceiling_successes':ceiling,'tracking_leaves_headroom':baseline_headroom}
r['learning_gate_pass']=rep_pass and baseline_headroom;r['training_status']='unrun';r['primary_gate_kind']='Prospectively frozen independent replication plus headroom beyond the pre-frozen legal tracking reference; legacy per-branch attainment not regraded.'
r['secondary_quality']={'fixed_successes':{p:sum(x['usable'] for x in primary if x['plan']==p) for p in PLANS},'ceiling_successes':sum(any(x['usable'] for x in primary if x['origin']==o) for o in range(230,238))}
(D/'final-report.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({k:r[k] for k in ['replication_checks','replication_gate_pass','learning_gate_pass','fresh_effect','pooled_effect','secondary_quality']},indent=2));print(json.dumps(r['frozen_references'],indent=2))
