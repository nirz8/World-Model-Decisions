"""One read-only provisional outcome snapshot, gated on all fixed picture judgments."""
import datetime
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_plan_review import answer
from wmd.coffee_plans import slots,summarize
from wmd.core import digest
from wmd.pilot_exchange import publish


def main():
    sources=[];visible=[]
    base=ROOT/'outputs/coffee_plan_interim_2026-11-09'
    for o in [210,211,212,213]:
        folder=base/f'origin{o}-geometry'
        pack=json.loads((folder/'public-pack.json').read_text())
        judged=json.loads((folder/'assistant-judgments.json').read_text())
        assert digest({k:v for k,v in pack.items() if k!='digest'})==pack['digest']
        assert judged['pack_sha256']==pack['digest'] and set(judged['items'])=={i['id'] for i in pack['items']}
        for item in pack['items']:
            assert sha256_file(folder/item['image'])==item['sha256']
            answer(judged['items'][item['id']])
        sources.append({'origin':o,'judgments_sha256':sha256_file(folder/'assistant-judgments.json'),
                        'fixed_at_utc':judged['fixed_at_utc'],'pack_sha256':pack['digest']})
    unlock=datetime.datetime.now(datetime.timezone.utc).isoformat()
    # The first read of new task outcomes or private item mappings follows all four guards.
    for o in [210,211,212,213]:
        key=json.loads((base/f'origin{o}/private-key.json').read_text())['items']
        judged=json.loads((base/f'origin{o}-geometry/assistant-judgments.json').read_text())
        for identity,value in judged['items'].items():visible.append({**key[identity],**value})
    code='''import json,sys
from pathlib import Path
r=Path('/raid/users_data/nsassy/World-Model-Decisions');sys.path.insert(0,str(r/'src'))
from wmd.coffee_plans import slots,summarize
run=r/'outputs/coffee_plan_comparison_2026-11-09/grasp-01';rows=slots();physical=[];origins={}
for o in [210,211,212,213]:origins[str(o)]={'proposals':json.loads((run/f'origin{o}-proposals.json').read_text())}
for row in rows:
    name='e'+str(row['origin'])+'-'+row['arm']+'-c'+str(row['candidate_seed'])+'-r'+str(row['repeat'])
    path=run/(name+'.json')
    if not path.is_file():continue
    final=json.loads(path.read_text());row.update(final)
    if final['status']!='finished':continue
    trace=[json.loads(s) for s in (r/'outputs/dgx_limits_2026-11-04'/final['sim_job']/'task-trace.jsonl').read_text().splitlines()]
    physical.append({**{k:final[k] for k in ['origin','arm','candidate_seed','continuation_seed','success','actions']},
        'first_both_finger_contact':next((t['episode_action_index'] for t in trace if t['both_finger_contact_proxy']),None),
        'peak_height_m':max(t['object_position'][2]-trace[0]['object_position'][2] for t in trace),
        'at128':trace[128] if final['arm']=='full32' and len(trace)>128 else None})
print(json.dumps({'status':'partial_not_final','summary':summarize(rows,origins),'origins':origins,'physical':physical,'rows':rows,
    'independent_array_audit_pending':True,'source_commit':json.loads((run/'run.json').read_text())['source_commit']}))
'''
    result=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx','python3 -B -'],
                          input=code,text=True,capture_output=True,check=True,timeout=40)
    data=json.loads(result.stdout);data.update(first_new_outcome_unlock_utc=unlock,fixed_reviews=sources,visible_event_labels=visible)
    publish(base/'outcomes-first-unlock.json',data)
    print(json.dumps({'first_new_outcome_unlock_utc':unlock,'summary':data['summary'],
                      'saved':str(base/'outcomes-first-unlock.json')},indent=2))


if __name__=='__main__':main()
