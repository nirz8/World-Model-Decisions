"""Independent CPU reconstruction of replay admissions and source/contact summaries."""
import gzip,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.comparison import admit_start
from wmd.observation_bundle import KEYS,IMAGES,read_bundle
B=ROOT/'outputs/mug_release_forensics_2026-11-16';M=B/'mirror';D=ROOT/'diagnostics/mug_release_forensics_2026-11-16/evidence';f=json.loads((B/'freeze.json').read_text())
def read(p):return json.loads(p.read_text())
def private(p):
 with gzip.open(p/'initial-private-state.json.gz','rt') as stream:j=json.load(stream)
 return j,read(p/'initial-physics.json')
def legal(j):
 out={k:np.array(j['obs_cache'][k],dtype=np.uint8 if k in IMAGES else np.float64) for k in KEYS}
 assert all(hashlib.sha256(x.tobytes()).hexdigest()==j['legal_hashes'][k] for k,x in out.items())
 return out
def delta(old,new):
 dif={k:np.abs(old[k].astype(np.int16)-new[k].astype(np.int16)) for k in IMAGES}
 return {'max_abs':max(int(x.max()) for x in dif.values()),'changed_channels':sum(int(np.count_nonzero(x)) for x in dif.values()),'proprio_exact':all(np.array_equal(old[k],new[k]) for k in KEYS if k not in IMAGES),'views_distinct':all(not np.array_equal(new[x],new[y]) for i,x in enumerate(IMAGES) for y in IMAGES[i+1:])}
def local(remote):
 n=remote.removeprefix('/raid/users_data/nsassy/World-Model-Decisions/');parts=n.split('/')
 if len(parts)>2 and parts[0]=='outputs' and parts[2]=='artifacts':parts.insert(2,'mirror')
 return ROOT.joinpath(*parts)
assert all(sha256_file(B/'source'/n)==h for n,h in f['source_sha256'].items())
assert all(sha256_file(local(n))==h for n,h in f['reference_files'].items())
summary={'schema':'wmd.release-forensics-audit.v1','new_independent_outcomes':0,'model_calls':0,'source_files':len(f['source_sha256']),'reference_hashes':len(f['reference_files']),'cases':[]};admissions=0
for origin in (226,234):
 case=f['cases'][str(origin)];ref=local(case['remote_reference']);folder=M/'artifacts'/f'mr06-e{origin}-mechanics';r=read(folder/'forensic-result.json');cfg=read(local(case['remote_protocol']));assert r['status']=='completed' and r['commands']==416
 oldtrace=[json.loads(x) for x in (ref/'task-trace.jsonl').read_text().splitlines()];trace=[json.loads(x) for x in (folder/'mechanics.jsonl').read_text().splitlines()];assert [x['index'] for x in trace]==list(range(376,417))
 for index in (0,96,192,384,400,416):
  op,oph=private(ref/'states'/str(index));new,nph=private(folder/('state'+str(index)));oldlegal,_=read_bundle(ref/'observations'/str(index));assert all(np.array_equal(legal(op)[k],oldlegal[k]) for k in KEYS)
  a=admit_start(op,oph,new,nph,delta(oldlegal,legal(new)),cfg);assert a==r['admissions'][str(index)] and a['development_admitted'];admissions+=1
 for t in trace:
  old=oldtrace[t['index']];assert t['hand']==old['gripper_site_position'] and t['mug']==old['object_position'] and t['mug_quaternion_wxyz']==old['object_quaternion_wxyz']
  assert len(t['arm_joints'])==7 and len(t['arm_jacobian_singular_values'])==6
  assert all(math.isfinite(c['normal_force_n']) and c['normal_force_n']>=0 for c in t['contacts'])
  assert all(abs(j['margin_rad']-min(j['position_rad']-j['range_rad'][0],j['range_rad'][1]-j['position_rad']))<1e-12 for j in t['arm_joints'])
 def between(t,one,two):return [c for c in t['contacts'] if any(one in n for n in c['geoms']) and any(two in n for n in c['geoms'])]
 checkpoints=[]
 for t in trace:
  if t['index'] not in (384,392,400,408,416):continue
  checkpoints.append({'index':t['index'],'robot_machine_normal_n':sum(c['normal_force_n'] for c in between(t,'robot0','coffee_machine')),'mug_machine_normal_n':sum(c['normal_force_n'] for c in between(t,'obj_','coffee_machine')),'mug_counter_normal_n':sum(c['normal_force_n'] for c in between(t,'obj_','counter')),'minimum_arm_limit_margin_rad':min(j['margin_rad'] for j in t['arm_joints']),'active_joint_limits':t['active_joint_limits'],'mug_tilt_deg':float(np.degrees(np.arccos(np.clip(Rotation.from_quat(t['mug_quaternion_wxyz'][1:]+t['mug_quaternion_wxyz'][:1]).as_matrix()[2,2],-1,1))))})
 summary['cases'].append({'origin':origin,'original_native_success':read(ref/'episode.json')['success'],'seconds':r['seconds'],'commands':416,'admissions':6,'trace_boundaries_exact':len(trace),'min_arm_joint_limit_margin_rad':min(j['margin_rad'] for t in trace for j in t['arm_joints']),'arm_joint_limits_active':any(any(str(x['joint']).startswith('robot0_joint') for x in t['active_joint_limits']) for t in trace),'checkpoints':checkpoints,'source_trace_sha256':sha256_file(ref/'task-trace.jsonl'),'mechanics_sha256':sha256_file(folder/'mechanics.jsonl')})
# Addendum: control images actually survive in its private observation cache.
# Verify their own legal hashes and independently recompute both image admissions.
control=ROOT/'outputs/mug_release_replication_2026-11-16/mirror/artifacts/mr05-motion-control';cr=read(control/'control-result.json');ref=ROOT/'outputs/mug_release_native_reach_2026-11-16/mirror/artifacts/mr04-e222-prefix';cfg=read(ROOT/'outputs/mug_release_replication_2026-11-16/input/protocol.json')
for i in (0,96):
 op,oph=private(ref/'states'/str(i));new,nph=private(control/('state'+str(i)));ol,_=read_bundle(ref/'observations'/str(i));a=admit_start(op,oph,new,nph,delta(ol,legal(new)),cfg);assert a==cr['admissions'][str(i)] and a['development_admitted']
summary.update(admissions_recomputed=admissions,commands_replayed=832,control_rgb_addendum={'private_cache_images_persisted':True,'independent_rgb_admissions_checked':2,'note':'Earlier control audit stated only recorded RGB deltas were available; private obs_cache plus legal hashes permit this stronger independent check. No new rendering or simulator calls.'})
closing=read(M/'closing.json');assert len(closing['jobs'])==3 and all(x['state']=='succeeded' for x in closing['jobs'].values());summary['closing']=closing;summary['force_limit']='Contact forces are source-recorded MuJoCo telemetry at20Hz command boundaries, not independently recomputed force solutions or interval peaks. Replays are observational; no contact-ablation causal test.'
D.mkdir(exist_ok=True);(D/'final-report.json').write_text(json.dumps(summary,indent=2)+'\n');(D/'freeze.json').write_text(json.dumps(f,indent=2)+'\n');print(json.dumps(summary,indent=2))
