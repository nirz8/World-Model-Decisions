import gzip,json,math,sys
from pathlib import Path
root=Path('/raid/users_data/nsassy/World-Model-Decisions');sys.path.insert(0,str(root/'src'))
from wmd.pilot_rules import max_numeric_difference,without_images
run=root/'outputs/coffee_sampling_2026-11-11/sampling-01'
old=json.loads((root/'outputs/coffee_plan_comparison_2026-11-09/grasp-01/result.json').read_text())
rows=[];new_states=[]
for kind in ('standard5','twenty20'):
 for repeat,stream in enumerate((195,196,197)):
  if kind=='standard5':job=next(r['sim_job'] for r in old['branches'] if r['origin']==210 and r['arm']=='full32' and r['candidate_seed']==195 and r['repeat']==repeat)
  else:job=f'cs-sampling-01-e210-p20-r{repeat}-sim'
  base=root/'outputs/dgx_limits_2026-11-04'/job
  task=[json.loads(s) for s in (base/'task-trace.jsonl').read_text().splitlines()]
  episode=json.loads((base/'episode.json').read_text());start=task[0];end=task[-1];endpoint=task[128]
  first=lambda key:next((t['episode_action_index'] for t in task if t[key]),None)
  rows.append({'profile':kind,'stream':stream,'success':episode['success'],'actions':len(task)-1,
   'object_xyz_at128':endpoint['object_position'],'gripper_xyz_at128':endpoint['gripper_site_position'],
   'object_height_change_at128_m':endpoint['object_position'][2]-start['object_position'][2],
   'gripper_object_distance_at128_m':endpoint['gripper_object_distance'],
   'grasp_proxy_at128':endpoint['both_finger_contact_proxy'],
   'first_grasp_proxy':first('both_finger_contact_proxy'),'first_machine_contact':first('coffee_machine_contact'),
   'final_target_xy_distance_m':end['target_xy_distance'],'final_gripper_object_distance_m':end['gripper_object_distance']})
  if kind=='twenty20':
   with gzip.open(base/'afterfirst/initial-private-state.json.gz','rt') as f:private=json.load(f)
   physics=json.loads((base/'afterfirst/initial-physics.json').read_text());new_states.append((private,physics))
checks=[{'repeat':i,'nonimage_exact':without_images(new_states[0][0])==without_images(s[0]),
         'physics_max_abs':max_numeric_difference(new_states[0][1],s[1]),
         'legal_hashes_exact':new_states[0][0]['legal_hashes']==s[0]['legal_hashes']} for i,s in enumerate(new_states)]
print(json.dumps({'scope':'Post-outcome descriptive start210 inspection; no new model calls, labels or physical-cause claim',
                  'rows':rows,'twenty_endpoint_repeat_checks':checks},indent=2))
