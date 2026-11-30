"""Compare independent image evidence with the archived simulator endpoint."""
import json,sys
from pathlib import Path
import numpy as np
from prepare import ROOT,OUT,archive
sys.path.insert(0,str(ROOT/'outputs/same_side_push_2026-11-24/source'))
from wide_route import read_front,as_pose
from choice import score
from reader import stereo

HERE=Path(__file__).resolve().parent
FRONT=('robot0_agentview_left','robot0_agentview_right')
KEYS=('future_image','future_image2')
crop=np.array([[224/212,0,-6*224/212],[0,224/212,-6*224/212],[0,0,1]])

def pose(seed,plan,mode,reader,repeat=None):
    d=archive(seed,plan)
    cal=json.loads((d/'calibration.json').read_text());o=np.array(cal['origin']);f=np.array(cal['frame'])
    with np.load(d/'obs0.npz') as z:pr=[z[k][:3] for k in ('projection','projection_right')]
    if mode=='raw':
        with np.load(d/'obs32.npz') as z:images=[z[k+'_image'][::-1] for k in FRONT]
    else:
        pr=[crop@p for p in pr]
        if mode=='forecast':
            path=OUT/f'predict{2+(seed-4500)%2}'/f'{seed}-{plan}-{repeat}.npz'
        else:path=OUT/'codec2'/f'{seed}-{plan}.npz'
        with np.load(path) as z:images=[z[('canonical_' if mode=='canonical' else '')+k] for k in KEYS]
    if reader=='box':
        from box_reader import fit_box
        return fit_box(images,pr,o,f)
    if reader=='stereo':return stereo(images,pr,o,f)
    obs={k+'_image':v[::-1] for k,v in zip(FRONT,images)}
    marks=as_pose(read_front(obs,dict(zip(FRONT,pr)),o,f))
    return (np.array(marks[:2]),None) if marks[0] is not None else (None,None)

def check(mode,reader):
    rows=[]
    for seed in (4400,4401,*range(4500,4508)):
        plans=('tight','wide') if seed>=4500 else ('left','right')
        entries=[]
        for p in plans:
            r=json.loads((archive(seed,p)/'result.json').read_text())
            post=np.array(r['initial']['found'][2]);truth=np.array(r['endpoint']['truth'])
            m,v=pose(seed,p,mode,reader)
            entries.append(dict(plan=p,readable=m is not None,views=v,truth=truth.tolist(),marks=None if m is None else m.tolist(),score=None if m is None else score(m,post),truth_score=score(truth,post),success=r['success']))
        a,b=entries;good=a['readable'] and b['readable']
        delta=lambda k:np.array(b[k])-np.array(a[k])
        true=delta('truth');measured=delta('marks') if good else None
        rows.append(dict(seed=seed,plans=entries,truth_dy_mm=1000*true[:,1].mean(),dy_mm=1000*measured[:,1].mean() if good else None,
                     effect_error_mm=float(1000*np.sqrt(np.mean(np.sum((measured-true)**2,axis=1)))) if good else None,
                     winner=max(entries,key=lambda e:e['score'])['plan'] if good else None))
    return rows

if __name__=='__main__':
    modes=sys.argv[1:] or ['raw','canonical','decoded']
    result={}
    for m in modes:
        for r in ('existing','stereo'):
            rows=check(m,r);result[m+'_'+r]=rows
            print(m,r,[(x['seed'],x['winner'],None if x['dy_mm'] is None else round(x['dy_mm'],1),round(x['truth_dy_mm'],1)) for x in rows])
    (OUT/('controls-'+'-'.join(modes)+'.json')).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
