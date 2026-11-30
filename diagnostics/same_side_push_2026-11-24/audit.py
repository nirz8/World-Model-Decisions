"""Independently check source identity, balanced starts, preserved labels and qualification."""
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
from run import ARCHIVE, BATCH, HERE, LOCAL, PLANS, SEEDS


def load(path):
    return json.loads(path.read_bytes())


def check():
    lock=load(HERE/'freeze.json')
    for name,sha in lock['files'].items():
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==sha
    assert load(LOCAL/BATCH/'source.json')==lock['worker_bundle']
    base=LOCAL/BATCH/'results'
    for name,b in [('tight_route.py','mirrorB'),('wide_route.py','mirrorC')]:
        assert (LOCAL/'source'/name).read_bytes()==(ARCHIVE/b/'route.py').read_bytes()
    data=load(HERE/'results.json');sealed=load(LOCAL/'sealed-choices.json')
    counts=Counter();patterns=Counter();flags=[];errors=[];joint=0
    hits_at_32=[];all_fail=Counter()
    for seed,row in zip(SEEDS,data['cases'],strict=True):
        assert row['seed']==seed
        flags.append((row['bypass'],row['edge'],row['yaw_deg']>=0))
        assert 5<=abs(row['yaw_deg'])<=20 and 12<=abs(row['post_y_mm']-row['block_y_mm'])<=28
        assert (38<=abs(row['block_y_mm'])<=52) if row['edge'] else (abs(row['block_y_mm'])<=4)
        successes={}
        for plan in PLANS:
            d=base/f'{seed}-{plan}-0';obj=load(d/'result.json')
            cmd=np.load(d/'commands.npy')
            assert np.array_equal(cmd[80:88,6],np.ones(8)) and np.all(cmd[88:,:6]==0)
            if plan=='tight': anchor=obj;tail=cmd[32:]
            else:
                assert anchor['initial']==obj['initial']
                np.testing.assert_array_equal(tail,cmd[32:])
            tr=obj['trace']
            contacts=any(t['hit'] for t in tr)
            inside=all(t['on'] for t in tr)
            finish=tr[-1]['min_x']*1000>105 and abs(tr[-1]['block'][1])*1000<75
            successes[plan]=inside and finish and not contacts
            assert successes[plan]==obj['success']
            if contacts and obj['first_hit']<=32:hits_at_32.append([seed,plan,obj['first_hit']])
            for name,val in row['plans'][plan]['failed_checks'].items():all_fail[name]+=val
            raw=obj['endpoint']['raw_found'][:2]
            if all(v is not None for v in raw):
                joint+=1
                errors.extend(1000*np.linalg.norm(np.asarray(raw)-obj['endpoint']['raw_truth'],axis=1))
        patterns[tuple(successes[p] for p in PLANS)]+=1
        picks=sealed[str(seed)]['choices']
        for name,plan in picks.items():counts[name]+=successes[plan]
        counts['true_pose']+=successes[row['picks']['true_pose']]
        counts['ceiling']+=any(successes.values())
    summary=data['summary']
    assert len(set(flags))==8 and counts['ceiling']==summary['ceiling']
    assert all(summary['completed'][k]==counts[k] for k in summary['completed'])
    assert joint==summary['readable'] and np.isclose(float(np.median(errors)),summary['median_dot_error_mm'])
    assert (patterns[(True,False)]>=2 and patterns[(False,True)]>=2 and joint>=15 and np.median(errors)<=5
            and counts['camera']>=max(counts['always_tight'],counts['always_wide'],counts['command'])+2)==summary['advance']
    result=dict(passed=True,archived_generators_exact=True,strata=len(set(flags)),commanded_and_camera_checked=True,
                outcome_counts=dict(counts),first_post_hits_by_step32=hits_at_32,
                failed_checks_including_overlaps=dict(all_fail),complete_primary_branches=2*sum(patterns.values()))
    path=HERE/'audit.json';text=json.dumps(result,sort_keys=True,indent=2)+'\n'
    if path.exists():assert path.read_text()==text
    else:path.write_text(text)
    print(text)


if __name__=='__main__':check()
