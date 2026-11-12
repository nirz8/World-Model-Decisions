"""Compact read-only snapshot of the owned bounded comparison."""
import json
from pathlib import Path
root=Path('/raid/users_data/nsassy/World-Model-Decisions');base=root/'outputs/grasp_approaches_2026-11-12';run=base/'grasp-01'
def read(p):return json.loads(p.read_text())
stages=[]
for n in ['preflight']+[f'prepare-e{o}' for o in (218,219,220,221)]+['preprocess']+[f'post-e{o}' for o in (218,219,220,221)]:
    p=base/n
    if p.exists():
        row={'stage':n,'calls':len(list(p.glob('request*.json'))),'completed':(p/'completed.json').exists() or (p/'report.json').exists(),'failed':(p/'failure.json').exists()}
        if (p/'failure.json').exists():row['failure']=read(p/'failure.json')['error']
        stages.append(row)
finished=[read(p) for p in run.glob('ga01-*-finished.json')];events=(run/'events.jsonl').read_text().splitlines() if (run/'events.jsonl').exists() else []
generated=sum(read(p).get('status')=='generated' for p in run.glob('*/model-replies/*.json'))
out={'stages':stages,'completed_new_trials':len(finished),'new_successes':sum(x['success'] is True for x in finished),'collection_calls':generated,'last_event':json.loads(events[-1]) if events else None}
if (base/'coordinator-result.json').exists():out['coordinator']=read(base/'coordinator-result.json')
job=root/'outputs/jobs/grasp01-coordinator/result.json';out['terminal']=job.exists()
if job.exists():out['job']=read(job)
print(json.dumps(out))
