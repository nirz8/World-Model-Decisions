"""Compare obvious opposite-side route forecasts to the measured large displacement."""
import json
import numpy as np
from grade import effect
from image_motion import centers,diff
from measure_bank import pose,OUT,HERE,archive,score
rows=[]
for o in (4400,4401):
    plans=('left','right');truth=[];post=None
    for p in plans:
        r=json.loads((archive(o,p)/'result.json').read_text())
        truth.append(r['endpoint']['truth']);post=np.array(r['initial']['found'][2])
    controls=diff(*(centers(OUT/'codec2'/f'{o}-{p}.npz','canonical_') for p in plans))
    for seed in (305,306,307):
        marks=[];info=[]
        for p in plans:
            m,v=pose(o,p,'forecast','box',seed);marks.append(m);info.append(v)
            with np.load(OUT/f'predict{2+o%2}'/f'{o}-{p}-{seed}.npz') as z:
                assert np.array_equal(z['commands'],np.load(archive(o,p)/'commands.npy')[:32])
                assert z['sample_seed']==seed and z['steps']==5 and z['command_error']<=1e-6
        prediction=diff(*(centers(OUT/f'predict{2+o%2}'/f'{o}-{p}-{seed}.npz') for p in plans))
        measurable=all(x is not None for x in marks)
        rows.append(dict(origin=o,seed=seed,measurable=[x is not None for x in marks],quality=info,
                         physical_effect=effect(marks,truth) if measurable else None,
                         truth_dy_mm=float(1000*(np.asarray(truth[1])-truth[0])[:,1].mean()),
                         orange_pixels=[dict(truth=None if a is None else a.tolist(),forecast=None if b is None else b.tolist()) for a,b in zip(controls,prediction)]))
(HERE/'positive-controls.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
