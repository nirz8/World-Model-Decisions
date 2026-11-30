"""Score sealed route forecasts, then compare to saved outcomes and motion."""
import json, hashlib, sys
from pathlib import Path
import numpy as np
from measure_bank import OUT,HERE,ROOT,archive,pose,score
from route import before_action,best
PLANS=('tight','wide');SEEDS=(305,306,307)

def effect(pred,actual):
    diff=lambda poses:np.array(poses[1])-np.array(poses[0])
    a,b=diff(pred),diff(actual)
    return dict(lateral_mm=float(1000*a[:,1].mean()),actual_lateral_mm=float(1000*b[:,1].mean()),
                error_mm=float(1000*np.sqrt(np.mean(np.sum((a-b)**2,axis=1)))),
                correct_direction=bool(np.sign(a[:,1].mean())==np.sign(b[:,1].mean())))

def main():
    rows=[];cache={}
    for origin in range(4500,4508):
        a=archive(origin,'tight');setup=json.loads((a/'setup.json').read_text())
        receipt=json.loads((a/'before_action.json').read_text())
        initial=setup['initial']['found'];post=np.array(initial[2])
        command=before_action(initial,receipt['direction'])
        assert command['choices']==receipt['choices']
        endpoints=[];scores={p:[] for p in PLANS}
        for p in PLANS:
            for seed in SEEDS:
                path=OUT/f'predict{2+(origin-4500)%2}'/f'{origin}-{p}-{seed}.npz'
                with np.load(path) as z:
                    assert np.array_equal(z['commands'],np.load(archive(origin,p)/'commands.npy')[:32])
                    assert z['command_error']<=1e-6 and z['steps']==5 and z['sample_seed']==seed
                m,view=pose(origin,p,'forecast','box',seed)
                sc=score(command['fallback'] if m is None else m,post)
                scores[p].append(sc)
                item=dict(seed=seed,plan=p,readable=m is not None,marks=None if m is None else m.tolist(),quality=view,score=sc,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                endpoints.append(item);cache[origin,p,seed]=item
        means={p:float(np.mean(s)) for p,s in scores.items()}
        rows.append(dict(origin=origin,scores=means,choice=best(means),command=command['choices']['command'],command_forecasts=command['forecasts'],
                         endpoints=endpoints,individual_choices=[best({p:scores[p][i] for p in PLANS}) for i in range(3)]))
    seal=OUT/'image-choices.json';seal.write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
    for row in rows:
        origin=row['origin'];actual=[];wins={}
        for p in PLANS:
            r=json.loads((archive(origin,p)/'result.json').read_text());actual.append(r['endpoint']['truth']);wins[p]=r['success']
        row['successes']=wins
        row['chosen_success']=wins[row['choice']];row['command_success']=wins[row['command']]
        row['command_effect']=effect([row['command_forecasts'][p] for p in PLANS],actual)
        row['zero_effect']=effect([np.zeros((2,2))]*2,actual)
        pairs=[[cache[origin,p,s]['marks'] for p in PLANS] for s in SEEDS]
        valid=[x for x in pairs if all(m is not None for m in x)]
        row['readable_pairs']=len(valid)
        row['sample_effects']=[effect(x,actual) if all(m is not None for m in x) else None for x in pairs]
        row['mean_matched_effect']=effect(np.mean(valid,axis=0),actual) if valid else None
    summary=dict(starts=8,samples=48,readable=sum(e['readable'] for r in rows for e in r['endpoints']),
                 readable_pairs=sum(r['readable_pairs'] for r in rows),entirely_readable_starts=sum(r['readable_pairs']==3 for r in rows),
                 fixes=sum(r['chosen_success'] and not r['command_success'] for r in rows),
                 breaks=sum(r['command_success'] and not r['chosen_success'] for r in rows),
                 forecast_completions=sum(r['chosen_success'] for r in rows),command_completions=sum(r['command_success'] for r in rows),
                 ceiling=sum(any(r['successes'].values()) for r in rows),choice_changes=sum(r['command']!=r['choice'] for r in rows),
                 seal_sha256=hashlib.sha256(seal.read_bytes()).hexdigest())
    (HERE/'results.json').write_text(json.dumps(dict(summary=summary,rows=rows),indent=2,allow_nan=False)+'\n')
    print(summary)
if __name__=='__main__':main()
