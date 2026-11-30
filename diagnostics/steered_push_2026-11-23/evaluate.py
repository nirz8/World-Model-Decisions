"""Grade each paired start and report whether any future-based choice adds a completion."""
from functools import lru_cache
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

from choice import SIDES, measured_change, predict, rank, score
from route import as_pose, read_front
from run import HERE, LOCAL, OLD

sys.path.insert(0,str(OLD))
from measure import CAM, detect


def load(path):
    return json.loads(path.read_bytes())


def save(path,data):
    data=json.dumps(data,indent=2,allow_nan=False,sort_keys=True)+'\n'
    if path.exists():assert path.read_text()==data, str(path)
    else:path.write_text(data)


@lru_cache(maxsize=8)
def reader(batch):
    path = LOCAL/batch/'route.py'
    if not path.exists():
        path = HERE/'route.py'
    spec = importlib.util.spec_from_file_location('recorded_route_'+batch,path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def obs(directory,step):
    cal=load(directory/'calibration.json')
    route=reader(directory.parent.parent.name)
    with np.load(directory/f'obs{step}.npz') as z:
        if 'projection_right' in z:
            found=route.read_front(z,{CAM:z['projection'],'robot0_agentview_right':z['projection_right']},np.array(cal['origin']),np.array(cal['frame']))
        else:
            found=detect(z[CAM+'_image'][::-1],z['projection'],np.array(cal['origin']),np.array(cal['frame']))
    return route.as_pose(found)


def commission(batch):
    folder=LOCAL/batch/'results'
    rows={};changes={s:[] for s in SIDES};errors=[]
    for seed in (4400,4401):
        rows[seed]={}
        trials=[]
        for side in SIDES:
            d=folder/f'{seed}-{side}-0';r=load(d/'result.json');trials.append(r)
            early=obs(d,32);start=obs(d,0)
            assert all((x is None and y is None) or np.allclose(x,y) for x,y in zip(early,r['endpoint']['found']))
            read=all(x is not None for x in start+early)
            rows[seed][side]=dict(success=r['success'],read=read,first_post=r['first_hit'],margin_mm=1000*(r['trace'][-1]['min_x']-.105),center32=r['trace'][31]['block'][:2])
            if read:
                changes[side].append(measured_change(start[:2],early[:2]))
                errors.extend(np.linalg.norm(np.array(r['endpoint']['raw_found'][:2])-r['endpoint']['raw_truth'],axis=1)*1000)
        assert trials[0]['initial']==trials[1]['initial'] and trials[0]['tail_sha']==trials[1]['tail_sha']
    only=[tuple(s for s in SIDES if v[s]['success']) for v in rows.values()]
    qa=min(map(len,changes.values()))==2 and bool(errors) and np.median(errors)<=5
    passed=set(only)=={('left',),('right',)} and qa
    summary=dict(batch=batch,qualified=bool(passed),cases=rows,median_dot_mm=float(np.median(errors)) if errors else None)
    save(HERE/(batch+'.json'),summary)
    if passed:
        model=dict(based_on=batch,mean_change={s:np.mean(v,axis=0).tolist() for s,v in changes.items()})
        save(HERE/'calibrated.json',model)
    print(json.dumps(summary))


def seal(batch):
    folder=LOCAL/batch/'results';model=load(HERE/'calibrated.json')['mean_change'];out={}
    for i in range(4410,4418):
        a=folder/f'{i}-left-0';start=obs(a,0)
        prior=predict(start,model)
        scores={};fallback={}
        for side in SIDES:
            d=folder/f'{i}-{side}-0'
            assert all((x is None and y is None) or np.allclose(x,y) for x,y in zip(obs(d,0),start))
            receipt=load(d/'before_action.json')
            assert prior['choices']==receipt['choices'] and prior['readable']==receipt['readable']
            if prior['readable']:
                for k in SIDES:np.testing.assert_allclose(prior['forecast'][k],receipt['forecast'][k],atol=1e-10,rtol=0)
            early=obs(d,32);fallback[side]=any(x is None for x in early[:2])
            if prior['readable']:
                points=prior['straight'] if fallback[side] else early[:2]
                scores[side]=score(points,start[2])
        out[str(i)]=dict(before=prior,recorded=rank(scores) if scores else 'left',camera_scores=scores,fallback=fallback)
    save(LOCAL/batch/'sealed.json',out)
    print('Eight decisions sealed',hashlib.sha256((LOCAL/batch/'sealed.json').read_bytes()).hexdigest())


def grade(batch):
    folder=LOCAL/batch/'results'
    sealed=load(LOCAL/batch/'sealed.json')
    slots=load(LOCAL/batch/'slots.json')
    assert slots==load(folder/'finished.json') and len(slots)==20 and load(LOCAL/batch/'exitcode')==0
    err=[];forecast_errors=[];effective=[];rows=[];controls=steps=substeps=0
    for i in range(4410,4418):
        pair={};plans={};oracle={};images=[];truth=[]
        sealrow=sealed[str(i)];before=sealrow['before']
        for side in SIDES:
            d=folder/f'{i}-{side}-0';r=load(d/'result.json')
            trials=[r]
            cmds=np.load(d/'commands.npy')
            assert cmds.shape==(96,7) and np.isfinite(cmds).all()
            plans[side]=cmds
            for rep in ([1] if i in (4410,4417) else []):
                replay=folder/f'{i}-{side}-{rep}';rr=load(replay/'result.json')
                np.testing.assert_array_equal(cmds,np.load(replay/'commands.npy'))
                assert all(rr[k]==r[k] for k in ('trace','initial','endpoint','final','success','command_sha','tail_sha'))
                trials.append(rr);controls+=1
            for t in trials:
                assert [s['t'] for s in t['trace']]==list(range(1,97)) and all(s['substeps']==25 for s in t['trace'])
                final=t['trace'][-1]; outcome=bool(all(s['on'] and not s['hit'] for s in t['trace']) and final['min_x']>.105 and abs(final['block'][1])<.075)
                assert t['success']==outcome
                steps+=96;substeps+=sum(s['substeps'] for s in t['trace'])
            images.append(r['initial'])
            pair[side]=dict(success=outcome,first_hit=r['first_hit'],margin_mm=round(1000*(final['min_x']-.105),2))
            target=np.array(r['endpoint']['truth']);truth.append(target)
            oracle[side]=score(target,r['post'])
            if not sealrow['fallback'][side]:
                err.extend(np.linalg.norm(np.array(r['endpoint']['raw_found'][:2])-r['endpoint']['raw_truth'],axis=1)*1000)
            if before['readable']:
                forecast_errors.append({k:float(np.linalg.norm(np.array(pts)-target,axis=1).mean()*1000)
                    for k,pts in [('straight',before['straight']),('command',before['command'][side]),('forecast',before['forecast'][side])]})
        assert images[0]==images[1]
        np.testing.assert_array_equal(plans['left'][32:],plans['right'][32:])
        assert not np.array_equal(plans['left'][:32],plans['right'][:32])
        if before['readable']:
            actual=truth[0]-truth[1]
            predicted=np.array(before['forecast']['left'])-np.array(before['forecast']['right'])
            effective.append({k:float(np.sqrt(np.mean(np.sum((v-actual)**2,axis=1)))*1000) for k,v in [('straight',np.zeros_like(actual)),('command',np.array(before['command']['left'])-np.array(before['command']['right'])),('forecast',predicted)]})
        picks=dict(left='left',right='right',**before['choices'],recorded=sealrow['recorded'],exact_pose=rank(oracle))
        success={k:pair[s]['success'] for k,s in picks.items()}
        rows.append(dict(seed=i,plans=pair,choices=picks,success=success,read_fallback=sealrow['fallback']))
    counts={k:sum(r['success'][k] for r in rows) for k in rows[0]['success']}
    ceiling=sum(any(p['success'] for p in r['plans'].values()) for r in rows)
    opportunity={tag:sum(tuple(s for s in SIDES if r['plans'][s]['success'])==key for r in rows)
                 for tag,key in [('left_only',('left',)),('right_only',('right',)),('both',SIDES),('neither',())]}
    read=16-sum(sum(r['read_fallback'].values()) for r in rows)
    best=max(counts[k] for k in ('away','straight','command','left','right'))
    checks=dict(opportunity=min(opportunity['left_only'],opportunity['right_only'])>=2,
                coverage=read>=15 and bool(err) and np.median(err)<=5,recorded_gain=counts['recorded']>=best+2)
    switches={k:dict(changed=sum(r['choices'][k]!=r['choices']['forecast'] for r in rows),
        fixed=sum(not r['success'][k] and r['success']['forecast'] for r in rows),
        lost=sum(r['success'][k] and not r['success']['forecast'] for r in rows)) for k in ('away','straight','command')}
    def means(items):
        return {k:float(np.mean([r[k] for r in items])) for k in items[0]} if items else {}
    results=dict(opportunity=opportunity,successes=counts,ceiling=ceiling,uniform=(counts['left']+counts['right'])/2,
        readable=read,median_dot_mm=float(np.median(err)) if err else None,switches=switches,
        average_landmark_error_mm=means(forecast_errors),plan_difference_error_mm=means(effective),
        audited_commands=steps,substeps=substeps,replays=controls,checks={k:bool(v) for k,v in checks.items()},advance=all(checks.values()),rows=rows)
    save(HERE/'results.json',results)
    print(json.dumps({k:v for k,v in results.items() if k!='rows'}))


if __name__=='__main__':
    {'commission':commission,'seal':seal,'grade':grade}[sys.argv[1]](sys.argv[2])
