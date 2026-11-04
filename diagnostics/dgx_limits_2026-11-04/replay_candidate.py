"""Replay one full candidate from a fresh fixed initial state; no selection claim."""
import json,time
from pathlib import Path
import numpy as np
from wmd.adapters.robocasa import RoboCasaSimulator
from wmd.observation_bundle import read_bundle,KEYS,IMAGES,write_bundle
from wmd.candidate_bundle import read_candidate
from wmd.assets import sha256_file
out=Path('/outputs');start=time.monotonic()
original,m=read_bundle('/inputs');candidate,cm=read_candidate('/candidate',m['digest'])
assert m['provenance']=={'task':'TurnOffMicrowave','layout':1,'style':1,'seed':195,'boundary':'initial','settling_steps':10}
sim=RoboCasaSimulator();report={'scope':'one engineering replay, not policy competence or research evidence','candidate_digest':cm['digest'],'input_digest':m['digest'],'forecast_steps':32,'continuation':'none'}
try:
 obs=sim.reset(195);report['reset_seconds']=time.monotonic()-start
 assert sim.env.get_ep_meta()['lang']==m['instruction']
 report['initial_differences']={k:{'max_abs':float(np.abs(obs[k].astype(float)-original[k]).max()),'changed_channels':int(np.count_nonzero(obs[k]!=original[k]))} for k in KEYS}
 assert all(np.array_equal(obs[k],original[k]) for k in KEYS if k not in IMAGES)
 # Image inequality is recorded, never silently accepted as strict reconstruction.
 report['strict_initial_rgb_equal']=all(np.array_equal(obs[k],original[k]) for k in IMAGES)
 steps=[];began=time.monotonic()
 for action in candidate['actions']:
  r=sim.step(action);steps.append({k:r[k] for k in ['actual_action','step','sim_time','reward','done','success']})
 report['execution_seconds']=time.monotonic()-began;report['steps_executed']=len(steps);report['steps']=steps
 report['terminal_success']=steps[-1]['success'];report['early_done']=any(x['done'] for x in steps)
 final=sim.observe();report['realized_bundle']=write_bundle(out/'realized-model-input',{k:final[k] for k in KEYS},m['instruction'],{'source_job':'candidate-replay','task':'TurnOffMicrowave','layout':1,'style':1,'seed':195,'boundary':'after32','settling_steps':10})
 np.savez_compressed(out/'private-physics.npz',qpos=sim.env.sim.data.qpos,qvel=sim.env.sim.data.qvel)
 report['private_physics_sha256']=sha256_file(out/'private-physics.npz')
 report['completed']=True
finally:
 sim.close();report['total_seconds']=time.monotonic()-start;(out/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='steps'}))
