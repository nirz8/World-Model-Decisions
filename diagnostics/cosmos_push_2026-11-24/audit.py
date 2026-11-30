"""Check the archived plans, actual controls, execution receipts, predictions and independent totals."""
from collections import Counter
import hashlib,json
import numpy as np
from measure_bank import HERE,OUT,KEYS,archive,score
from prepare import NAMES
from grade import PLANS,SEEDS

def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    for n,digest in read(HERE/'freeze.json').items():assert sha(HERE/n)==digest,n
    for path,digest in read(OUT/'inputs.json').items():assert sha(OUT/path)==digest,path
    for folder in ('codec2','embed3','predict2','predict3'):
        assert (OUT/folder/'status.txt').read_text().strip()=='0'
    assert len(list((OUT/'codec2').glob('*.npz')))==20
    controls=read(HERE/'camera-controls.json')['decoded_box']
    assert [x['seed'] for x in controls]==[4400,4401,*range(4500,4508)]
    readout=read(HERE/'results.json');rows=readout['rows'];s=readout['summary']
    assert len(rows)==8 and s['seal_sha256']==sha(OUT/'image-choices.json')
    counts=Counter();maxerror=0
    for gpu in (2,3):
        launch=read(OUT/f'predict{gpu}'/'launch.json');binds=launch['binds']
        assert '/inputs' in binds.values() and not any('codec-input' in k or 'same_side_push' in k for k in binds)
        calls=read(OUT/f'predict{gpu}'/'calls.json');assert len(calls)==35
        assert Counter((c['seed'],c['steps'],c['frames']) for c in calls)==Counter({(195,5,5):5,**{(k,5,6):10 for k in SEEDS}})
    for row in rows:
        seed=row['origin'];pairs={p:archive(seed,p) for p in PLANS}
        with np.load(OUT/'predict-input'/f'{seed}.npz') as input0:
            assert set(input0.files)==set(NAMES)
            for p,d in pairs.items():
                with np.load(d/'obs0.npz') as z:
                    assert all(np.array_equal(input0[k],z[k]) for k in NAMES)
        a,b=[np.load(d/'commands.npy') for d in pairs.values()]
        assert np.array_equal(a[32:],b[32:]) and not np.array_equal(a[:32],b[:32])
        commands=read(pairs['tight']/'before_action.json');physical={p:read(d/'result.json')['success'] for p,d in pairs.items()}
        assert row['successes']==physical
        scores={p:[] for p in PLANS}
        for e in row['endpoints']:
            p=e['plan'];path=OUT/f'predict{2+(seed-4500)%2}'/f'{seed}-{p}-{e["seed"]}.npz'
            assert sha(path)==e['sha256']
            with np.load(path) as z:
                assert set(z.files)=={*KEYS,'future_wrist_image','commands','command_error','sample_seed','steps'}
                assert z['sample_seed']==e['seed'] and z['steps']==5
                assert all(z[k].shape==(224,224,3) and z[k].dtype==np.uint8 and z[k].ptp()>0 for k in (*KEYS,'future_wrist_image'))
                maxerror=max(maxerror,float(z['command_error']))
                assert np.array_equal(z['commands'],np.load(pairs[p]/'commands.npy')[:32])
            from route import before_action
            initial=read(pairs[p]/'setup.json')['initial']['found']
            fallback=before_action(initial,commands['direction'])['fallback']
            sc=score(e['marks'] if e['readable'] else fallback,np.array(initial[2]))
            assert abs(sc-e['score'])<1e-12;scores[p].append(sc)
            counts['samples']+=1;counts['readable']+=int(e['readable'])
        for v in scores.values():assert len(v)==3
        choice='wide' if sum(scores['wide'])>sum(scores['tight']) else 'tight'
        command=commands['choices']['command']
        assert (choice,command)==(row['choice'],row['command'])
        for name,cond in dict(forecast_completions=physical[choice],command_completions=physical[command],fixes=physical[choice] and not physical[command],
                              breaks=physical[command] and not physical[choice],ceiling=any(physical.values()),choice_changes=choice!=command).items():counts[name]+=int(cond)
    assert maxerror<=1e-6
    for k,v in counts.items():assert s[k]==v
    (HERE/'audit.json').write_text(json.dumps(dict(passed=True,counts=dict(counts),max_command_error=maxerror,base_context_calls=10,primary_forecast_calls=48,control_forecast_calls=12,
        source_hashes=len(read(HERE/'freeze.json')),input_hashes=len(read(OUT/'inputs.json')),control_endpoints=20,
        prompt_control=read(OUT/'embed3'/'check.json'),new_simulator_trials=0),indent=2)+'\n')
if __name__=='__main__':main()
