"""Recompute success, matched-state choices, forecast errors and controls directly from archives."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

from run import LOCAL,HERE,SIDES


def read(path):
    return json.loads(path.read_bytes())


def digest(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def main():
    batch=LOCAL/sys.argv[1]
    for name,sha in read(HERE/'freeze.json')['hashes'].items():
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==sha,name
    # Check the physical worker and scoring sources used before any fresh action.
    archive=read(batch/'source.json')
    for name,sha in archive.items():
        path=batch/name
        if not path.is_file():path=HERE/name
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha,name
    out=batch/'results'
    r=read(HERE/'results.json')
    sealed=read(batch/'sealed.json')
    source=read(HERE/'calibrated.json')['based_on']
    trained=read(LOCAL/source/'source.json')
    for f in ('worker.py','measure.py','launch.py','route.py'):
        assert archive[f]==trained[f],f
    counts=Counter();oppo=Counter();scores={};deltas={};contacts=[]
    num_frames=num_replays=0
    for seed in range(4410,4418):
        legal=sealed[str(seed)];final={};sides={};endpoints=[]
        for side in SIDES:
            folder=out/f'{seed}-{side}-0'
            trial=read(folder/'result.json')
            sides[side]=trial
            cmd=np.load(folder/'commands.npy')
            assert digest(cmd)==trial['command_sha'] and digest(cmd[32:])==trial['tail_sha']
            assert read(folder/'before_action.json')['choices']==legal['before']['choices']
            trace=trial['trace'];blocked=[t['t'] for t in trace if t['hit']]
            assert trial['first_hit']==next(iter(blocked),None)
            final[side]=bool(not blocked and all(t['on'] for t in trace) and trace[-1]['min_x']>.105 and abs(trace[-1]['block'][1])<.075)
            assert final[side]==trial['success']
            for t,key in ((0,'initial'),(32,'endpoint'),(96,'final')):
                with np.load(folder/f'obs{t}.npz') as data:
                    for name,sha in trial[key]['observation_hashes'].items():
                        assert digest(data[name])==sha
                    if t==0:projs=[data[k] for k in ('projection','projection_right')]
                    else:
                        assert all(np.array_equal(data[k],v) for k,v in zip(('projection','projection_right'),projs))
                num_frames+=1
            if seed in (4410,4417):
                other=out/f'{seed}-{side}-1'
                rep=read(other/'result.json')
                for name in ('initial','endpoint','final','success','trace','command_sha','tail_sha'):assert rep[name]==trial[name]
                assert read(other/'before_action.json')==read(folder/'before_action.json')
                num_replays+=1
            gt=np.array(trial['endpoint']['truth']);endpoints.append(gt)
            if legal['before']['readable']:
                for key in ('straight','command','forecast'):
                    pred=np.asarray(legal['before'][key] if key=='straight' else legal['before'][key][side])
                    scores.setdefault(key,[]).append(1000*np.linalg.norm(pred-gt,axis=1).mean())
            contacts.append(dict(seed=seed,side=side,first_hit=trial['first_hit'],early_center_y_mm=round(1000*gt[:,1].mean(),2),success=final[side]))
        assert sides['left']['initial']==sides['right']['initial'] and sides['left']['tail_sha']==sides['right']['tail_sha']
        picks={'left':'left','right':'right',**legal['before']['choices'],'recorded':legal['recorded']}
        for k,side in picks.items():counts[k]+=final[side]
        check=next(row for row in r['rows'] if row['seed']==seed)
        assert all(final[k]==check['plans'][k]['success'] for k in SIDES)
        oppo[(final['left'],final['right'])]+=1
        if legal['before']['readable']:
            for k in ('straight','command','forecast'):
                diff=0. if k=='straight' else np.diff(np.array([legal['before'][k][s] for s in SIDES]),axis=0)[0]
                delta=(endpoints[1]-endpoints[0])-diff
                deltas.setdefault(k,[]).append(1000*np.sqrt((delta**2).sum(axis=1).mean()))
    assert all(v==r['successes'][k] for k,v in counts.items())
    assert 8-oppo[(False,False)]==r['ceiling']
    for dic,field in ((scores,'average_landmark_error_mm'),(deltas,'plan_difference_error_mm')):
        for k,v in dic.items():np.testing.assert_allclose(np.mean(v),r[field][k])
    receipt=dict(status='passed',source_files=len(archive),verified_primary_snapshots=num_frames,replays=num_replays,
                 camera_choice_digest=hashlib.sha256((batch/'sealed.json').read_bytes()).hexdigest(),
                 current_rule_at_ceiling=counts['away']==r['ceiling'],contacts=contacts,
                 post_contacts_by_32=sum(c['first_hit'] is not None and c['first_hit']<=32 for c in contacts),
                 plan_difference_improvements={k:sum(float(a)<float(b) for a,b in zip(deltas['forecast'],deltas[k])) for k in ('straight','command')})
    (HERE/'audit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print({k:v for k,v in receipt.items() if k!='contacts'})


if __name__=='__main__':main()
