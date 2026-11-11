"""Post-outcome orientation diagnostic; it never changes the frozen native utility."""
import json,math
from pathlib import Path
root=Path('/raid/users_data/nsassy/World-Model-Decisions')
old=json.loads((root/'outputs/coffee_plan_comparison_2026-11-09/grasp-01/result.json').read_text())
def up_local(q):
 w,x,y,z=q;n=math.sqrt(sum(v*v for v in q));w,x,y,z=[v/n for v in q]
 return [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]
rows=[]
for origin in (210,211,212,213):
 for profile in ('standard5','twenty20'):
  for repeat in range(3):
   job=(next(r['sim_job'] for r in old['branches'] if r['origin']==origin and r['arm']=='full32' and r['candidate_seed']==195 and r['repeat']==repeat)
        if profile=='standard5' else f'cs-sampling-01-e{origin}-p20-r{repeat}-sim')
   base=root/'outputs/dgx_limits_2026-11-04'/job
   e=json.loads((base/'episode.json').read_text());assert e['completed']
   task=[json.loads(s) for s in (base/'task-trace.jsonl').read_text().splitlines()]
   a,b=[up_local(t['object_quaternion_wxyz']) for t in (task[0],task[-1])]
   tilt=math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(a,b))))))
   rows.append({'origin':origin,'profile':profile,'stream':195+repeat,'native_success':e['success'],
                'final_tilt_degrees_relative_initial_upright':tilt,'actions':len(task)-1})
print(json.dumps({'scope':'post-outcome quaternion diagnostic only; no threshold or relabelled native outcomes','rows':rows},indent=2))
