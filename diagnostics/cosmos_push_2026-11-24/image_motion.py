"""Coarse RGB-only action effect when a full block pose cannot be read."""
import json
from pathlib import Path
import numpy as np
from measure_bank import OUT,HERE,KEYS
from box_reader import view_data

def centers(path,prefix=''):
    with np.load(path) as z:
        views=[view_data(z[prefix+k]) for k in KEYS]
    return [None if v is None else v[-1] for v in views]

def diff(a,b):
    return [None if x is None or y is None else y-x for x,y in zip(a,b)]

def main():
    rows=[]
    for origin in range(4500,4508):
        plans=('tight','wide')
        real=diff(*(centers(OUT/'codec2'/f'{origin}-{p}.npz','canonical_') for p in plans))
        decoded=diff(*(centers(OUT/'codec2'/f'{origin}-{p}.npz') for p in plans))
        for seed in (305,306,307):
            files=[OUT/f'predict{2+(origin-4500)%2}'/f'{origin}-{p}-{seed}.npz' for p in plans]
            forecast=diff(*(centers(f) for f in files))
            for view,(actual,pred,control) in enumerate(zip(real,forecast,decoded)):
                row=dict(origin=origin,seed=seed,view=KEYS[view],actual_px=None if actual is None else actual.tolist(),
                         forecast_px=None if pred is None else pred.tolist(),codec_px=None if control is None else control.tolist())
                if actual is not None and pred is not None and np.linalg.norm(actual)>0:
                    row.update(dot_agrees=bool(actual@pred>0),actual_size=float(np.linalg.norm(actual)),pred_size=float(np.linalg.norm(pred)),
                               squared_error=float(np.sum((actual-pred)**2)),zero_squared_error=float(actual@actual))
                rows.append(row)
    result=HERE/'image-motion.json';result.write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
