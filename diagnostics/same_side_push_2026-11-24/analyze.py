"""Commit camera-only choices before opening any of the paired physical outcomes."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from run import BATCH, HERE, LOCAL, PLANS, SEEDS

sys.path.insert(0, str(LOCAL/'source'))
from choice import score
from measure import CAM
from route import as_pose, before_action, best, read_front, scene

TRIALS=LOCAL/BATCH/'results'
RIGHT='robot0_agentview_right'


def read(path):
    return json.loads(path.read_bytes())


def persist(path,data):
    raw=json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n'
    if path.exists():
        assert path.read_text()==raw,path
    else:
        with path.open('x') as stream:stream.write(raw)


def directory(seed,plan,repeat=0):
    return TRIALS/f'{seed}-{plan}-{repeat}'


def array_hash(value):
    return hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest()


def camera(d,t):
    cal=read(d/'calibration.json')
    assert set(cal)=={'origin','frame'}
    with np.load(d/f'obs{t}.npz') as snap:
        proj={CAM:snap['projection'],RIGHT:snap['projection_right']}
        raw=read_front(snap,proj,np.array(cal['origin']),np.array(cal['frame']))
    return as_pose(raw), raw


def consistent_points(first,second):
    for left,right in zip(first,second,strict=True):
        if left is None or right is None:
            assert left is None and right is None
        else:np.testing.assert_allclose(left,right,rtol=0,atol=1e-10)


def seal():
    choices={}
    for seed in SEEDS:
        d=directory(seed,'tight')
        initial,_=camera(d,0)
        expected=before_action(initial,scene(seed).bypass)
        points={};missing={}
        for plan in PLANS:
            branch=directory(seed,plan)
            consistent_points(camera(branch,0)[0],initial)
            receipt=read(branch/'before_action.json')
            assert receipt['choices']==expected['choices'] and receipt['direction']==expected['direction'] and receipt['readable']==expected['readable']
            if expected['readable']:
                for p in PLANS:
                    np.testing.assert_allclose(receipt['scores'][p],expected['scores'][p],rtol=0,atol=1e-10)
            early,_=camera(branch,32)
            missing[plan]=any(x is None for x in early[:2])
            if expected['readable']:
                endpoint=expected['fallback'] if missing[plan] else early[:2]
                points[plan]=score(endpoint,initial[2])
        choices[seed]={'choices':dict(expected['choices'],camera=best(points) if points else 'tight'),
            'early_scores':points,'missing':missing,'current_readable':expected['readable'],
            'command_scores':expected.get('scores',{}),'bypass':expected['direction']}
    persist(LOCAL/'sealed-choices.json',choices)
    print('Eight choices sealed:',hashlib.sha256((LOCAL/'sealed-choices.json').read_bytes()).hexdigest())


def verify_branch(seed,plan,repeat):
    d=directory(seed,plan,repeat);r=read(d/'result.json')
    assert (r['seed'],r['side'],r['repeat'])==(seed,plan,repeat)
    cmd=np.load(d/'commands.npy')
    assert cmd.shape==(96,7) and np.isfinite(cmd).all()
    assert array_hash(cmd)==r['command_sha'] and array_hash(cmd[32:])==r['tail_sha']
    assert np.all(cmd[:,3:6]==0) and np.all(cmd[:,6]==1)
    for t,key in ((0,'initial'),(32,'endpoint'),(96,'final')):
        with np.load(d/f'obs{t}.npz') as snap:
            for field,sha in r[key]['observation_hashes'].items():assert array_hash(snap[field])==sha
            projections=np.stack((snap['projection'],snap['projection_right']))
            if t==0:frozen=projections.copy()
            else:np.testing.assert_array_equal(frozen,projections)
        observed,dots=camera(d,t)
        consistent_points(observed,r[key]['found'])
        consistent_points(dots,r[key]['raw_found'])
    trace=r['trace']
    assert [s['t'] for s in trace]==list(range(1,97)) and all(s['substeps']==25 for s in trace)
    hits=[s['t'] for s in trace if s['hit']]
    contacts=[s['t'] for s in trace if s['push']]
    first_hit=next(iter(hits),None)
    assert first_hit==r['first_hit'] and next(iter(contacts),None)==r['first_touch']
    end=trace[-1]
    cut={'hit_post':bool(hits),'short_of_finish':end['min_x']<=.105,
         'outside_lane':abs(end['block'][1])>=.075,'left_counter':any(not s['on'] for s in trace)}
    success=not any(cut.values())
    assert success==r['success']
    return r,cmd,dict(success=success,first_hit=first_hit,first_finger_contact=r['first_touch'],failed_checks=cut,
                      final_lane_margin_mm=1000*(.075-abs(end['block'][1])),final_finish_margin_mm=1000*(end['min_x']-.105))


def grade():
    base=LOCAL/BATCH;sealed=read(LOCAL/'sealed-choices.json')
    source=read(base/'source.json')
    assert source==read(LOCAL/'source/source.json')
    for name,sha in source.items():assert hashlib.sha256((LOCAL/'source'/name).read_bytes()).hexdigest()==sha
    slots=read(base/'slots.json')
    assert slots==read(TRIALS/'finished.json') and len(slots)==20 and read(base/'exitcode')==0
    counts={k:0 for k in ('always_tight','always_wide','command','camera','true_pose')}
    groups={k:0 for k in ('tight_only','wide_only','both','neither')}
    rows=[];err=[];replays=0;readable=0
    for seed in SEEDS:
        s=scene(seed);sealed_row=sealed[str(seed)];parts={};true_scores={}
        pair={};steps={}
        for plan in PLANS:
            r,cmd,physical=verify_branch(seed,plan,0)
            pair[plan]=r;steps[plan]=cmd;parts[plan]=physical
            np.testing.assert_allclose(r['post'],[.09,s.post_y],atol=1e-12)
            if not sealed_row['missing'][plan]:
                errors=np.linalg.norm(np.array(r['endpoint']['raw_found'][:2])-r['endpoint']['raw_truth'],axis=1)*1000
                err.extend(errors.tolist());readable+=1
            true_scores[plan]=score(r['endpoint']['truth'],r['post'])
            if seed in (4500,4507):
                rr,rc,_=verify_branch(seed,plan,1);np.testing.assert_array_equal(rc,cmd)
                for key in ('initial','endpoint','final','trace','success','tail_sha'):assert rr[key]==r[key]
                assert read(directory(seed,plan,0)/'before_action.json')==read(directory(seed,plan,1)/'before_action.json')
                replays+=1
        assert pair['tight']['initial']==pair['wide']['initial'] and pair['tight']['tail_sha']==pair['wide']['tail_sha']
        np.testing.assert_array_equal(steps['tight'][32:],steps['wide'][32:])
        assert not np.array_equal(steps['tight'][:32],steps['wide'][:32])
        winners=[p for p in PLANS if parts[p]['success']]
        group={0:'neither',2:'both'}.get(len(winners)) or winners[0]+'_only'
        groups[group]+=1
        picks=dict(sealed_row['choices'],true_pose=best(true_scores))
        for k,p in picks.items():counts[k]+=int(parts[p]['success'])
        rows.append(dict(seed=seed,edge=s.edge,block_y_mm=1000*s.block_y,post_y_mm=1000*s.post_y,
                    yaw_deg=float(np.rad2deg(s.yaw)),bypass=s.bypass,group=group,plans=parts,picks=picks,
                    camera_fallback=sealed_row['missing'],true_scores=true_scores))
    baseline=max(counts[k] for k in ('always_tight','always_wide','command'))
    ceiling=8-groups['neither'];gap=counts['camera']-baseline
    median=float(np.median(err)) if err else None
    gate={'opportunity':min(groups['tight_only'],groups['wide_only'])>=2,
          'gain':gap>=2,'readout':readable>=15 and median is not None and median<=5}
    changes={}
    for method in ('always_tight','always_wide','command'):
        changed=[row for row in rows if row['picks']['camera']!=row['picks'][method]]
        switches=[int(row['plans'][row['picks']['camera']]['success'])-int(row['plans'][row['picks'][method]]['success']) for row in changed]
        changes[method]={'switched':len(changed),'fixed':switches.count(1),'lost':switches.count(-1),'outcome_ties':switches.count(0)}
    both_read=[row for row in rows if not any(row['camera_fallback'].values()) and sealed[str(row['seed'])]['current_readable']]
    summary=dict(advance=all(gate.values()),criteria=gate,groups=groups,completed=counts,best_simple=baseline,
                 ceiling=ceiling,gain=gap,readable=readable,median_dot_error_mm=median,
                 uniform_expected=(counts['always_tight']+counts['always_wide'])/2,
                 jointly_readable=dict(starts=len(both_read),successes=sum(row['plans'][row['picks']['camera']]['success'] for row in both_read)),
                 changes=changes,exact_replays=replays,starts=len(rows),command_steps=96*len(slots),
                 physics_substeps=96*25*len(slots),seal_sha256=hashlib.sha256((LOCAL/'sealed-choices.json').read_bytes()).hexdigest())
    persist(HERE/'results.json',dict(summary=summary,cases=rows))
    print(json.dumps(summary,indent=1))


if __name__=='__main__':
    {'seal':seal,'grade':grade}[sys.argv[1]]()
