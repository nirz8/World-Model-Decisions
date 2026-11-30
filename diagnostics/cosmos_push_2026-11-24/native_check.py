"""Re-read a familiar task's archived action-conditioned forecasts and recorded endpoints."""
import json
import numpy as np
from prepare import ROOT
from measure_bank import HERE
base=ROOT/'outputs/grasp_approaches_2026-11-12/mirror'
stats=json.loads((ROOT/'models/policy/robocasa_dataset_statistics.json').read_text())
lo,hi=[np.array(stats[k])[2:5] for k in ('proprio_min','proprio_max')]
rows=[]
for origin in range(218,222):
    plans=('side_minus','side_plus')
    actual=[np.load(base/f'preprocess/input/actuals/e{origin}-{p}/observation.npz')['robot0_eef_pos'] for p in plans]
    truth=(actual[1]-actual[0])*1000
    pred=[]
    for repeat in range(3):
        ends=[]
        for p in plans:
            with np.load(base/f'prepare-e{origin}/{p}-native-r{repeat}.npz') as z:
                v=z['normalized_proprio'][2:5];ends.append(.5*(v+1)*(hi-lo)+lo)
        pred.append((ends[1]-ends[0])*1000)
    mean=np.mean(pred,axis=0)
    rows.append(dict(origin=origin,truth_mm=truth.tolist(),forecast_mm=np.array(pred).tolist(),
                     mean_error_mm=float(np.linalg.norm(mean-truth)),no_difference_error_mm=float(np.linalg.norm(truth)),
                     direction_agrees=bool(mean@truth>0)))
(HERE/'native-check.json').write_text(json.dumps(dict(task='CoffeeSetupMug',horizon=32,denoising_steps=1,
    plans=list(plans),output='predicted end-effector position',rows=rows),indent=2)+'\n')
