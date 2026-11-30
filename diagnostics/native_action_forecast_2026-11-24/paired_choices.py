"""Independently replace shared pose and route contrast on the eight saved push decisions."""
import json
import sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'outputs/same_side_push_2026-11-24/source'))
from choice import score
from route import REAR_MARK,best

PLANS=('tight','wide')
MODES=('cosmos','shared_actual','difference_actual','both_actual')
def parts(landmarks):
    """Return midpoint across plans and wide-minus-tight contrast, in calibrated world axes."""
    points=np.asarray(landmarks)
    axes=points[:,1]-points[:,0]
    np.testing.assert_allclose(np.linalg.norm(axes,axis=1),2*REAR_MARK,atol=1e-10)
    headings=np.arctan2(axes[:,1],axes[:,0])
    dyaw=np.arctan2(np.sin(headings[1]-headings[0]),np.cos(headings[1]-headings[0]))
    assert abs(dyaw)<np.pi/2
    centers=points.mean(1)
    return np.r_[centers.mean(0),headings[0]+dyaw/2],np.r_[centers[1]-centers[0],dyaw]

def reconstruct(common,difference):
    result=[]
    for sign in (-.5,.5):
        x,y,theta=common+sign*difference
        axis=REAR_MARK*np.array([np.cos(theta),np.sin(theta)])
        result.append(np.stack(([x,y]-axis,[x,y]+axis)))
    return np.array(result)

def main():
    saved=json.loads((ROOT/'diagnostics/cosmos_push_2026-11-24/results.json').read_text())
    directory=ROOT/'outputs/same_side_push_2026-11-24/pilot01/results'
    rows=[]
    for row in saved['rows']:
        origin=row['origin']
        branches=[json.loads((directory/f'{origin}-{p}-0/result.json').read_text()) for p in PLANS]
        truth=np.array([b['endpoint']['truth'] for b in branches])
        post=np.array(branches[0]['initial']['found'][2])
        common,contrast=parts(truth)
        results={key:[] for key in MODES}
        for seed in (305,306,307):
            native=np.array([next(e['marks'] for e in row['endpoints'] if e['plan']==p and e['seed']==seed) for p in PLANS])
            base,delta=parts(native)
            for key,(c,d) in zip(MODES,((base,delta),(common,delta),(base,contrast),(common,contrast)),strict=True):
                marks=reconstruct(c,d)
                if key=='cosmos':np.testing.assert_allclose(marks,native,rtol=0,atol=1e-12)
                if key=='both_actual':np.testing.assert_allclose(marks,truth,rtol=0,atol=1e-12)
                results[key].append(dict(seed=seed,scores={p:score(m,post) for p,m in zip(PLANS,marks)},
                    endpoint_error_mm=float(np.linalg.norm(marks-truth,axis=2).mean()*1000),
                    contrast_error_mm=float(np.linalg.norm((marks[1]-marks[0])-(truth[1]-truth[0]),axis=1).mean()*1000)))
        modes={}
        for key,values in results.items():
            means={p:float(np.mean([v['scores'][p] for v in values])) for p in PLANS}
            pick=best(means)
            modes[key]=dict(pick=pick,success=row['successes'][pick],mean_scores=means,samples=values)
        assert modes['cosmos']['pick']==row['choice']
        for p in PLANS:assert abs(modes['cosmos']['mean_scores'][p]-row['scores'][p])<1e-12
        rows.append(dict(origin=origin,successes=row['successes'],modes=modes))
    totals={}
    for mode in MODES:
        baseline=[r['modes']['cosmos']['success'] for r in rows]
        chosen=[r['modes'][mode]['success'] for r in rows]
        errors=[s['endpoint_error_mm'] for r in rows for s in r['modes'][mode]['samples']]
        totals[mode]=dict(completions=sum(chosen),fixes=sum(b and not a for a,b in zip(baseline,chosen)),
            breaks=sum(a and not b for a,b in zip(baseline,chosen)),mean_endpoint_error_mm=float(np.mean(errors)))
    result=dict(archive_only=True,independent_starts=len(rows),totals=totals,rows=rows)
    (HERE/'paired-choices.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(totals)
    for row in rows:print(row['origin'],[row['modes'][k]['pick'] for k in MODES])
if __name__=='__main__':main()
