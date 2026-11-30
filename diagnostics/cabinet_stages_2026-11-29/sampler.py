"""Freeze independent, stratified development, qualification and confirmation manifests."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import qmc


HERE=Path(__file__).resolve().parent


def cases(start,count,random_seed):
    rng=np.random.default_rng(random_seed)
    rows=[]
    for fixture in ("left","right"):
        for outer in (False,True):
            unit=qmc.LatinHypercube(d=3,seed=int(rng.integers(2**30))).random(count//4)
            low,high=(18.,35.) if outer else (-19.,11.)
            for side,depth,height in unit:
                rows.append(dict(fixture=fixture,side_mm=round(low+(high-low)*side,3),
                                 depth_mm=round(-12+26*depth,3),height_mm=round(-24+48*height,3),
                                 lead_scale=.45))
    return [dict(seed=start+i,**rows[k]) for i,k in enumerate(rng.permutation(len(rows)))]


if __name__=="__main__":
    for name,start,count,seed in (("development",6300,24,271129),("qualification",6400,16,281129),
                                  ("confirmation",6500,64,291129)):
        path=HERE/(name+".json")
        content=json.dumps(cases(start,count,seed),indent=2)+"\n"
        if path.exists():
            assert path.read_text()==content
        else:
            path.write_text(content)
        print(name,hashlib.sha256(content.encode()).hexdigest())
