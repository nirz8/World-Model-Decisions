"""Read legal camera snapshots, seal selectors, then audit outcomes and technical replays."""
import json
import hashlib
from pathlib import Path

import numpy as np
from measure import CAM, MARK, detect, endpoints, score

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'outputs'/HERE.name
SIDES=('left','right')


def read(path):
    return json.loads(path.read_text())


def estimate(path, step, calibration):
    with np.load(path/f'obs{step}.npz') as z:
        return detect(z[CAM+'_image'][::-1],z['projection'],np.array(calibration['origin']),np.array(calibration['frame']))


def choose(scores):
    return max(SIDES,key=scores.__getitem__)


def measure(paths):
    # This function has access only to predeclared calibration and RGB at steps 0 and 32.
    calibration=read(paths['left']/'calibration.json')
    assert set(calibration)=={'origin','frame'}
    begin=estimate(paths['left'],0,calibration)
    detected={p:estimate(paths[p],32,calibration) for p in SIDES}
    fallback={p:any(x is None for x in detected[p][:2]) for p in SIDES}
    if any(x is None for x in begin):
        return dict(current_readable=False,endpoint_fallback=fallback,recorded='left',straight='left',turn='left')
    initial=np.array(begin[:2]);post=begin[2]
    geom=initial+[.04,0.]
    direction=initial[1]-initial[0];direction/=np.linalg.norm(direction)
    aim=1 if post[1]>=initial.mean(axis=0)[1] else -1
    side_turn={}
    scores={}
    for p,sgn in [('left',1),('right',-1)]:
        lever=-.030*direction+sgn*.010*np.array([-direction[1],direction[0]])
        side_turn[p]=float(aim*lever[1])
        marks=geom if fallback[p] else np.array(detected[p][:2])
        scores[p]=score(marks,post)
    return dict(current_readable=True,endpoint_fallback=fallback,recorded=choose(scores),straight='left',
                straight_score=score(geom,post),turn=choose(side_turn),turn_scores=side_turn,scores=scores)


def main():
    folders={}
    for b in sorted(BASE.glob('pilot*')):
        for d in (b/'results').glob('*-*-*'):
            if not d.is_dir() or not (d/'result.json').exists():continue
            assert d.name not in folders
            folders[d.name]=d
    origins=list(range(4100,4108))
    expected={f'{i}-{p}-0' for i in origins for p in SIDES} | {f'{i}-{p}-1' for i in (4100,4107) for p in SIDES}
    assert set(folders)==expected
    cases={}
    for i in origins:
        paths={p:folders[f'{i}-{p}-0'] for p in SIDES}
        sel=measure(paths)
        cases[i]=dict(selectors=sel)
    seal=json.dumps(cases,sort_keys=True,allow_nan=False).encode()
    (BASE/'sealed-camera-choices.json').write_bytes(seal)
    errors=[];replays=[];unreadable=0;tags=[];initial_exact=True
    for i in origins:
        c=cases[i]; rows={}
        for p in SIDES:
            d=folders[f'{i}-{p}-0']
            r=read(d/'result.json');rows[p]=r
            assert (r['seed'],r['side'],r['repeat'])==(i,p,0)
            assert len(r['trace'])==96 and all(s['substeps']>0 for s in r['trace'])
            truth=bool(all(s['on'] and not s['hit'] for s in r['trace']) and r['trace'][-1]['min_x']>.105 and abs(r['trace'][-1]['block'][1])<.075)
            assert truth==r['success']
            with np.load(d/'obs32.npz') as z:
                found=detect(z[CAM+'_image'][::-1],z['projection'],np.array(r['origin']),np.array(r['frame']))
            if any(x is None for x in found[:2]):unreadable+=1
            else:
                error=np.linalg.norm(np.array(found[:2])-r['endpoint']['truth'],axis=1)*1000
                errors.extend(error.tolist())
            if i in (4100,4107):
                rr=read(folders[f'{i}-{p}-1']/'result.json')
                assert rr['success']==r['success'] and rr['command_sha']==r['command_sha']
                assert rr['trace']==r['trace'] and all(rr[k]['physics']==r[k]['physics'] for k in ('initial','endpoint','final'))
                replays.append(dict(seed=i,side=p,exact_task_trace=True,exact_cameras=all(rr[k]['observation_hashes']==r[k]['observation_hashes'] for k in ('initial','endpoint','final'))))
        a,b=rows.values()
        assert a['initial']['physics']==b['initial']['physics'] and a['tail_sha']==b['tail_sha']
        initial_exact &= a['initial']['observation_hashes']==b['initial']['observation_hashes']
        c['outcomes']={p:r['success'] for p,r in rows.items()}
        c['first_contact']={p:r['first_touch'] for p,r in rows.items()}
        c['first_post_contact']={p:r['first_hit'] for p,r in rows.items()}
        c['finish_margin_mm']={p:1000*(r['trace'][-1]['min_x']-.105) for p,r in rows.items()}
        c['pose_scores']={p:score(np.array(r['endpoint']['truth']),np.array(r['post'])) for p,r in rows.items()}
        c['selectors']['actual_pose']=choose(c['pose_scores'])
        tags.append(('both' if all(c['outcomes'].values()) else 'left' if a['success'] else 'right' if b['success'] else 'neither'))
    tallies={k:sum(c['outcomes'][c['selectors'][k]] for c in cases.values()) for k in ('turn','straight','recorded','actual_pose')}
    tallies.update({p:sum(c['outcomes'][p] for c in cases.values()) for p in SIDES})
    tallies['ceiling']=sum(any(c['outcomes'].values()) for c in cases.values())
    tallies['uniform_expected']=(tallies['left']+tallies['right'])/2
    counts={k:tags.count(k) for k in (*SIDES,'both','neither')}
    technical=unreadable<=1 and bool(errors) and np.median(errors)<=5
    baseline=max(tallies[k] for k in ('turn','straight','left','right'))
    gate=dict(both_directions=min(counts[p] for p in SIDES)>=2,two_extra=tallies['recorded']>=baseline+2,
              camera=bool(technical))
    result=dict(cases=cases,decisions=counts,completions=tallies,gate=gate,advance=all(gate.values()),
                endpoint_readable=16-unreadable,median_landmark_mm=float(np.median(errors)) if errors else None,
                max_landmark_mm=max(errors,default=None),initial_observations_exact=initial_exact,
                replays=replays,choice_seal_sha256=hashlib.sha256(seal).hexdigest())
    assert initial_exact
    for k in ('all','jointly_readable'):
        sub=[c for c in cases.values() if k=='all' or c['selectors']['current_readable'] and not any(c['selectors']['endpoint_fallback'].values())]
        result[k]=dict(starts=len(sub),camera_successes=sum(c['outcomes'][c['selectors']['recorded']] for c in sub))
    (HERE/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=1))


if __name__=='__main__':main()
