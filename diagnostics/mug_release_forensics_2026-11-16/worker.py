"""Two source-exact replays to inspect contact/kinematic state, not utility trials."""
import argparse,gzip,json,time
from pathlib import Path
import mujoco
import numpy as np
from wmd.adapters.robocasa import RoboCasaSimulator
from wmd.assets import sha256_file
from wmd.comparison import admit_start
from wmd.observation_bundle import IMAGES,KEYS,read_bundle
from wmd.pilot_snapshot import snapshot
from wmd.pilot_exchange import publish
p=argparse.ArgumentParser();p.add_argument('--origin',type=int,required=True);a=p.parse_args()
REF,OUT,INPUT=Path('/reference'),Path('/outputs'),Path('/calibration')
cfg=json.loads((INPUT/'protocol.json').read_text());freeze=json.loads(Path('/freeze.json').read_text());case=freeze['cases'][str(a.origin)]
assert sha256_file(REF/'commands.npz')==case['commands_sha256']
assert sha256_file(REF/'episode.json')==case['episode_sha256']
with np.load(REF/'commands.npz',allow_pickle=False) as z:actions=z['actions'][:416].copy()
assert actions.shape==(416,7)
sim=RoboCasaSimulator(task='CoffeeSetupMug');count=0;started=time.monotonic();admissions={};report={'status':'running','origin':a.origin,'model_calls':0,'new_independent_outcomes':0,'sample_rate_hz':20,'force_scope':'Last physics substep at each command boundary, not an interval maximum.'}
def admission():
 dest=OUT/('state'+str(count));dest.mkdir();snapshot(sim,dest)
 with gzip.open(REF/'states'/str(count)/'initial-private-state.json.gz','rt') as f:old=json.load(f)
 current=json.loads((dest/'initial-private-state.json').read_text());physics=json.loads((dest/'initial-physics.json').read_text());oldphysics=json.loads((REF/'states'/str(count)/'initial-physics.json').read_text())
 obs=sim.observe();ref,_=read_bundle(REF/'observations'/str(count));delta={k:np.abs(obs[k].astype(np.int16)-ref[k].astype(np.int16)) for k in IMAGES}
 d={'max_abs':max(int(x.max()) for x in delta.values()),'changed_channels':sum(int(np.count_nonzero(x)) for x in delta.values()),'proprio_exact':all(np.array_equal(obs[k],ref[k]) for k in KEYS if k not in IMAGES),'views_distinct':all(not np.array_equal(obs[x],obs[y]) for i,x in enumerate(IMAGES) for y in IMAGES[i+1:])}
 result=admit_start(old,oldphysics,current,physics,d,cfg);admissions[str(count)]=result;assert result['development_admitted']
 path=dest/'initial-private-state.json'
 with gzip.open(path.with_suffix('.json.gz'),'wt',compresslevel=1) as f:f.write(path.read_text())
 path.unlink()
def trace():
 e=sim.env;m=e.sim.model._model;d=e.sim.data._data;site=e.robots[0].eef_site_id['right'];contacts=[]
 obj=set(e.objects['obj'].contact_geoms)
 for i in range(d.ncon):
  c=d.contact[i];names=[mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,int(g)) or str(int(g)) for g in (c.geom1,c.geom2)]
  if not (any(n in obj or 'robot0' in n or 'gripper0' in n for n in names)):continue
  force=np.zeros(6);mujoco.mj_contactForce(m,d,i,force)
  contacts.append({'geoms':names,'distance_m':float(c.dist),'normal_force_n':float(force[0]),'contact_force_frame':force.tolist()})
 joints=[];dofs=[]
 for i in range(m.njnt):
  name=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_JOINT,i) or str(i)
  if not name.startswith('robot0_joint'):continue
  q=float(d.qpos[m.jnt_qposadr[i]]);low,high=m.jnt_range[i];dofs.append(int(m.jnt_dofadr[i]))
  joints.append({'name':name,'position_rad':q,'range_rad':[float(low),float(high)],'margin_rad':float(min(q-low,high-q))})
 limits=[]
 for i in range(d.nefc):
  if int(d.efc_type[i])==int(mujoco.mjtConstraint.mjCNSTR_LIMIT_JOINT):
   jid=int(d.efc_id[i]);limits.append({'joint':mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_JOINT,jid),'force':float(d.efc_force[i])})
 jp=np.zeros((3,m.nv));jr=np.zeros((3,m.nv));mujoco.mj_jacSite(m,d,jp,jr,site)
 return {'index':count,'hand':d.site_xpos[site].tolist(),'mug':d.xpos[e.obj_body_id['obj']].tolist(),'mug_quaternion_wxyz':d.xquat[e.obj_body_id['obj']].tolist(),'contacts':contacts,'arm_joints':joints,'active_joint_limits':limits,'arm_jacobian_singular_values':np.linalg.svd(np.vstack([jp[:,dofs],jr[:,dofs]]),compute_uv=False).tolist()}
try:
 sim.reset(a.origin);admission()
 with (OUT/'mechanics.jsonl').open('x') as f:
  for action in actions:
   result=sim.step(action);count+=1
   assert result['actual_action']==list(map(float,action))+[0.,0.,0.,0.,-1.]
   assert not result['success'],'Unexpected native success; stop rather than post-success execution'
   if count>=376:f.write(json.dumps(trace(),allow_nan=False)+'\n');f.flush()
   if count in (96,192,384,400,416):admission()
 report['status']='completed'
finally:
 sim.close();report.update(commands=count,admissions=admissions,seconds=time.monotonic()-started,reference=case);publish(OUT/'forensic-result.json',report)
