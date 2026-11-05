"""One fixed native kitchen and a declared action prefix; engineering only."""
import argparse,gc,hashlib,json,random,time
from pathlib import Path
import mujoco
import numpy as np
from wmd.adapters.robocasa import RoboCasaSimulator

parser=argparse.ArgumentParser();parser.add_argument('--force-gc',action='store_true');parser.add_argument('--skip-stationary',action='store_true');parser.add_argument('--seed',type=int,default=195);args=parser.parse_args()
OUT=Path('/outputs');CAMERAS=['robot0_agentview_left','robot0_agentview_right','robot0_eye_in_hand']
LEGAL=[c+'_image' for c in CAMERAS]+['robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat']
def pack(x):
 if isinstance(x,np.ndarray):return x.tolist()
 if isinstance(x,np.generic):return x.item()
 if isinstance(x,(tuple,list)):return [pack(v) for v in x]
 if isinstance(x,dict):return {str(k):pack(v) for k,v in x.items()}
 if x is None or isinstance(x,(str,int,float,bool)):return x
 raise TypeError(type(x).__name__)
def sha(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def diff(a,b):
 d=np.abs(a.astype(np.int16)-b.astype(np.int16))
 return {'max':int(d.max()),'mean':float(d.mean()),'changed_pixels':int(np.any(d,axis=-1).sum())}
def snapshot(sim,label):
 e=sim.env;data=e.sim.data;obs=sim.observe()
 # Private diagnostic state never enters the separate legal model-input file.
 state={name:np.asarray(getattr(data,name)).copy() for name in ['qpos','qvel','act','ctrl','qacc_warmstart','qfrc_applied','xfrc_applied','mocap_pos','mocap_quat','userdata']}
 state['time']=np.asarray(data.time)
 np.savez_compressed(OUT/(label+'-physics.npz'),**state)
 np.savez_compressed(OUT/(label+'-model-input.npz'),**{k:obs[k] for k in LEGAL})
 controllers={}
 for index,robot in enumerate(e.robots):
  for name,c in robot.part_controllers.items():
   row={'class':type(c).__name__}
   for field in ['goal_pos','goal_ori','origin_pos','origin_ori','goal_qpos','goal_vel','kp','kd','control_dim','use_delta','input_type','input_ref_frame','_goal_update_mode','new_update']:
    if hasattr(c,field):
     try:row[field]=pack(getattr(c,field))
     except TypeError:row[field]={'unknown_type':type(getattr(c,field)).__name__}
   controllers[str(index)+':'+name]=row
 observables={k:{f:pack(getattr(v,f)) for f in ['_time_since_last_sample','_current_delay','_current_observed_value','_sampled'] if hasattr(v,f)} for k,v in e._observables.items()}
 report={'timestep':e.timestep,'cur_time':e.cur_time,'done':e.done,'controllers':controllers,
  'grippers':{str(i):{k:{'class':type(g).__name__,'current_action':pack(g.current_action)} for k,g in r.gripper.items()} for i,r in enumerate(e.robots)},
  'fixture_latches':{k:pack(v._turned_on) for k,v in e.fixtures.items() if hasattr(v,'_turned_on')},
  'env_rng':pack(e.rng.bit_generator.state),'python_rng':pack(random.getstate()),'numpy_rng':pack(np.random.get_state()),
  'observables':observables,'obs_cache':pack(e._obs_cache),'legal_shapes':{k:list(obs[k].shape) for k in LEGAL},
  'legal_hashes':{k:sha(obs[k]) for k in LEGAL}}
 (OUT/(label+'-private-state.json')).write_text(json.dumps(report,indent=2)+'\n')
 return report

started=time.monotonic();sim=RoboCasaSimulator();summary={'task':'TurnOffMicrowave','layout':1,'style':1,'seed':args.seed,'scope':'engineering fixture; no policy, no selection-opportunity claim'}
try:
 sim.reset(args.seed);summary['reset_seconds']=time.monotonic()-started
 e=sim.env;summary.update(action_dim=e.action_dim,model_nq=e.sim.model.nq,model_nv=e.sim.model.nv,
  control_freq=e.control_freq,robot_class=type(e.robots[0]).__name__,composite_controller=type(e.robots[0].composite_controller).__name__,instruction=e.get_ep_meta()['lang'])
 snapshot(sim,'initial')
 from wmd.observation_bundle import write_bundle,KEYS
 observation=sim.observe()
 summary['legal_bundle']=write_bundle(OUT/'legal-model-input',{k:observation[k] for k in KEYS},summary['instruction'],
  {'task':summary['task'],'layout':1,'style':1,'seed':args.seed,'boundary':'initial','settling_steps':10})
 # Characterize native shadows without changing environment/camera processing.
 stationary={};render_started=time.monotonic()
 for camera in ([] if args.skip_stationary else CAMERAS):
  frames=[e.sim.render(width=224,height=224,camera_name=camera).copy() for _ in range(10)]
  stationary[camera]=[diff(frames[0],f) for f in frames[1:]]
  np.savez_compressed(OUT/(camera+'-stationary.npz'),frames=frames)
 summary['stationary']=stationary;summary['render_seconds']=time.monotonic()-render_started
 from OpenGL import EGL
 summary['context_before_gc']=bool(EGL.eglGetCurrentContext())
 if args.force_gc:gc.collect()
 summary['forced_gc']=args.force_gc
 summary['context_after_gc']=bool(EGL.eglGetCurrentContext())
 prefix=np.zeros((32,7));prefix[:8,0]=0.05;prefix[8:16,0]=-0.05
 steps=[];step_started=time.monotonic()
 for action in prefix:
  result=sim.step(action)
  steps.append({k:result[k] for k in ['actual_action','step','sim_time','reward','done','success']})
 summary['step_seconds']=time.monotonic()-step_started
 np.save(OUT/'prefix.npy',prefix);snapshot(sim,'prefix32')
 summary['context_after_prefix']=bool(EGL.eglGetCurrentContext())
 summary['steps']=steps;summary['completed']=True
finally:
 sim.close();summary['total_seconds']=time.monotonic()-started
 (OUT/'kitchen.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k not in ['steps','stationary']}))
