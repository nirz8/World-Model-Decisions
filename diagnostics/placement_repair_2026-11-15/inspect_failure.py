"""CPU-only timing of the retained open-and-tip failure; no new integration."""
import json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
b=ROOT/'outputs/placement_release_2026-11-15/mirror/artifacts/pr02-e219-body_target-r0'
t=[json.loads(x) for x in (b/'task-trace.jsonl').read_text().splitlines()];s=[json.loads(x) for x in (b/'steps.jsonl').read_text().splitlines()]
release=next(x['episode_action_index'] for x in s if x['phase']=='open');tilts={}
for threshold in (10,20,30,60):
    i=next((i for i in range(release,len(t)) if math.degrees(math.acos(max(-1,min(1,1-2*(t[i]['object_quaternion_wxyz'][1]**2+t[i]['object_quaternion_wxyz'][2]**2)))))>threshold),None)
    tilts[str(threshold)]=None if i is None else {'episode_action_index':i,'phase':s[i-1]['phase'],'xy_mm':1000*t[i]['target_xy_distance']}
r={'cpu_only':True,'physics_steps':0,'model_calls':0,'job':b.name,'first_open_command':release,'first_lift_open_command':next(x['episode_action_index'] for x in s if x['phase']=='lift_open'),'first_withdrawal_command':next(x['episode_action_index'] for x in s if x['phase']=='withdraw'),'first_tilt_exceedances_degrees':tilts,'source_sha256':{p.name:sha256_file(p) for p in (b/'episode.json',b/'task-trace.jsonl',b/'steps.jsonl')},'interpretation':'Initial tilt/region exit occurs during stationary opening, before the scheduled lift and withdrawal. Exact contact cause is not established.'}
p=ROOT/'outputs/placement_repair_2026-11-15/failure-detail.json';p.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
