"""Describe byte-level plan sensitivity and sample variability in fixed-seed forecasts."""
import json
from itertools import combinations
import numpy as np
from measure_bank import OUT,HERE,KEYS
rows=[]
for o in (4400,4401,*range(4500,4508)):
    plans=('tight','wide') if o>=4500 else ('left','right')
    rgb={}
    for p in plans:
        for seed in (305,306,307):
            with np.load(OUT/f'predict{2+o%2}'/f'{o}-{p}-{seed}.npz') as z:
                rgb[p,seed]=np.stack([z[k] for k in KEYS]).astype(np.float32)
    mae=lambda a,b:float(np.abs(a-b).mean()/255)
    actual=[]
    for p in plans:
        with np.load(OUT/'codec2'/f'{o}-{p}.npz') as z:actual.append(np.stack([z[k] for k in KEYS]).astype(np.float32))
    paired=[mae(rgb[plans[0],seed],rgb[plans[1],seed]) for seed in (305,306,307)]
    noise=[mae(rgb[p,a],rgb[p,b]) for p in plans for a,b in combinations((305,306,307),2)]
    rows.append(dict(origin=o,both_front_views_paired_plan_mae=paired,same_plan_different_seed_mae=noise,decoded_real_pair_mae=mae(*actual)))
(HERE/'pixel-sensitivity.json').write_text(json.dumps(rows,indent=2)+'\n')
