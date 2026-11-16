"""One empty-hand pose control; no policy inference or task-utility claim."""
import gzip,json,time
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from wmd.adapters.robocasa import RoboCasaSimulator
from wmd.assets import sha256_file
from wmd.comparison import admit_start
from wmd.observation_bundle import IMAGES,KEYS,read_bundle
from wmd.pilot_snapshot import snapshot
from wmd.targeted_grasp import pose_command
from wmd.pilot_exchange import publish
REF,OUT,INPUT=Path('/control-reference'),Path('/outputs'),Path('/calibration')
cfg=json.loads((INPUT/'protocol.json').read_text());manifest=json.loads((INPUT/'manifest.json').read_text())
assert sha256_file(REF/'commands.npz')==manifest['control_commands_sha256'];assert sha256_file(REF/'episode.json')==manifest['control_episode_sha256']
with np.load(REF/'commands.npz',allow_pickle=False) as z:prefix=z['actions'][:96].copy()
sim=RoboCasaSimulator(task='CoffeeSetupMug');started=time.monotonic();count=0;checks=[];admissions={};commands=[]
report={'status':'running','completed':False,'control_origin':222,'model_calls':0,'free_space_gate_pass':False}
def observe():
 e=sim.env;s=e.robots[0].eef_site_id['right'];p=e.sim.data.site_xpos[s].copy();obj=e.sim.data.body_xpos[e.obj_body_id['obj']].copy()
 return {'index':count,'hand':p.tolist(),'rotation':e.sim.data.site_xmat[s].reshape(3,3).copy().tolist(),'controller_rotation':e.robots[0].part_controllers['right'].origin_ori.copy().tolist(),'mug':obj.tolist(),'hand_mug_distance':float(np.linalg.norm(p-obj)),'finger_contact':bool(e._check_grasp(e.robots[0].gripper['right'],e.objects['obj']))}
def admission():
 dest=OUT/('state'+str(count));dest.mkdir();snapshot(sim,dest)
 with gzip.open(REF/'states'/str(count)/'initial-private-state.json.gz','rt') as f:old=json.load(f)
 current=json.loads((dest/'initial-private-state.json').read_text());physics=json.loads((dest/'initial-physics.json').read_text());oldphysics=json.loads((REF/'states'/str(count)/'initial-physics.json').read_text())
 obs=sim.observe();ref,_=read_bundle(REF/'observations'/str(count));delta={k:np.abs(obs[k].astype(np.int16)-ref[k].astype(np.int16)) for k in IMAGES}
 d={'max_abs':max(int(x.max()) for x in delta.values()),'changed_channels':sum(int(np.count_nonzero(x)) for x in delta.values()),'proprio_exact':all(np.array_equal(obs[k],ref[k]) for k in KEYS if k not in IMAGES),'views_distinct':all(not np.array_equal(obs[x],obs[y]) for i,x in enumerate(IMAGES) for y in IMAGES[i+1:])}
 a=admit_start(old,oldphysics,current,physics,d,cfg);assert a['development_admitted'];admissions[str(count)]=a
 # Keep state private/compact; this is not a learner input.
 path=dest/'initial-private-state.json'
 with gzip.open(path.with_suffix('.json.gz'),'wt',compresslevel=1) as f:f.write(path.read_text())
 path.unlink()
try:
 sim.reset(222);admission()
 with (OUT/'steps.jsonl').open('x') as steps,(OUT/'control-trace.jsonl').open('x') as trace:
  trace.write(json.dumps(observe())+'\n')
  def execute(action,phase,target=None,orientation=None):
   global count
   before=observe();result=sim.step(action);count+=1;commands.append(list(map(float,action)))
   assert result['actual_action']==list(map(float,action))+[0.,0.,0.,0.,-1.]
   row={k:result[k] for k in ('actual_action','step','sim_time','success')};row.update(index=count,phase=phase,target=target,orientation=orientation,before=before)
   steps.write(json.dumps(row)+'\n');steps.flush();trace.write(json.dumps(observe())+'\n');trace.flush()
   assert not result['success'],'Unexpected native success censors positive control; no post-success stepping'
  for a in prefix:execute(a,'prefix')
  admission();anchor=np.array(observe()['hand']);rot=np.array(observe()['rotation']);outward=np.array(json.loads((REF/'episode.json').read_text())['frozen_geometry']['outward'])
  def segment(target,n,phase,grip_mode):
   for i in range(n):
    t=observe();a=pose_command(target,rot,t['hand'],t['rotation'],t['controller_rotation'],grip_mode(i));a[:6]=np.clip(a[:6],-.3,.3);execute(a,phase,np.asarray(target).tolist(),rot.tolist())
    if i==15 and phase in ('here','lower15','inward30'):
     t=observe();error=float(np.linalg.norm(np.array(t['hand'])-target));angle=float(np.degrees(Rotation.from_matrix(rot@np.array(t['rotation']).T).magnitude()))
     checks.append({'phase':phase,'index':count,'error_m':error,'angle_deg':angle,'no_object_contact':not t['finger_contact'],'hand_mug_distance_m':t['hand_mug_distance'],'pass':error<=.003 and angle<=3. and not t['finger_contact'] and t['hand_mug_distance']>=.08})
  segment(anchor+[0.,0.,.10],32,'clear_open',lambda i:-1.)
  anchor=np.array(observe()['hand'])
  for name,delta in [('here',np.zeros(3)),('lower15',np.array([0.,0.,-.015])),('inward30',-.030*outward)]:
   segment(anchor+delta,32,name,lambda i:1. if i<16 else -1.)
   segment(anchor,16,'return',lambda i:0.)
 report.update(status='completed',completed=True,free_space_gate_pass=len(checks)==3 and all(x['pass'] for x in checks))
finally:
 sim.close();np.savez_compressed(OUT/'commands.npz',actions=np.array(commands));report.update(actions=count,checks=checks,admissions=admissions,seconds=time.monotonic()-started);publish(OUT/'control-result.json',report)
