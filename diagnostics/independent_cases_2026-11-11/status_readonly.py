"""Compact read-only snapshot; no job launch, retry, mutation or actuation."""
import json
from pathlib import Path
base=Path('/raid/users_data/nsassy/World-Model-Decisions/outputs/independent_cases_2026-11-11');run=base/'indep-01'
events=[]
if (run/'events.jsonl').exists():
    for line in (run/'events.jsonl').read_text().splitlines():
        try:events.append(json.loads(line))
        except json.JSONDecodeError:pass
branches=[e for e in events if e.get('event')=='branch_finished'];queries=0
for p in run.glob('*/model-replies/??????.json'):
    try:queries+=json.loads(p.read_text()).get('status')=='generated'
    except json.JSONDecodeError:pass
stages=[]
for n in ('setup','preprocess','e218','e219','e220','e221'):
    p=base/n
    if p.exists():stages.append({'stage':n,'calls':len(list(p.glob('trace*.json'))),'completed':(p/'completed.json').exists() or (p/'report.json').exists(),'failed':(p/'failure.json').exists()})
done=base/'coordinator-result.json';job=base.parent/'jobs/independent01-coordinator/result.json'
result={'collection_queries':queries,'completed_trials':len(branches),'successes':sum(e['success'] for e in branches),
        'last_event':events[-1] if events else None,'evidence_stages':stages,'terminal':done.exists() or job.exists()}
if result['terminal']:result['coordinator']=json.loads((done if done.exists() else job).read_text())
print(json.dumps(result))
