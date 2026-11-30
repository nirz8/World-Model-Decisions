"""Distinguish uncertainty between live alternatives from uncertainty near two failures."""
import numpy as np
from evaluate import HERE,dump,read
from late_evaluate import OPTIONS,truth
from right_challenge import PHASE

cases=read(HERE/(PHASE+".json"));grid=read(HERE/(PHASE+"-grid-choices.json"))
forecasts=read(HERE/(PHASE+"-forecast-choices.json"));aug=read(HERE/(PHASE+"-augmented-grid-choices.json"))
rows=[]
for c in cases:
    n=c["seed"];k=str(n);y,_,_=truth(n)
    selected=dict(visual=forecasts[k]["direct"],visual_plus_five=forecasts[k]["five"]["choice"],
                  visual_plus_calibrated=forecasts[k]["corrected"]["choice"],grid=grid[k]["grid_direct"],
                  grid_plus_five=aug[k]["five"]["choice"],grid_plus_calibrated=aug[k]["corrected"]["choice"])
    rows.append(dict(seed=n,depth_mm=c["depth_mm"],half=c["half"],outcomes=y.astype(int).tolist(),
                     successes={m:int(y[OPTIONS.index(v)]) for m,v in selected.items()}))
summary={}
for key,test in (("uniform",lambda r:r["half"]=="uniform"),
                 ("boundary_near_one_mm",lambda r:r["half"]=="boundary" and r["depth_mm"]<3),
                 ("boundary_near_seven_mm",lambda r:r["half"]=="boundary" and r["depth_mm"]>=3)):
    group=[r for r in rows if test(r)];labels=np.array([r["outcomes"] for r in group])
    summary[key]=dict(n=len(group),achievable=int(labels.max(1).sum()),only_continue=int(((labels[:,0]==1)&(labels[:,1]==0)).sum()),
                      only_turn=int(((labels[:,1]==1)&(labels[:,0]==0)).sum()),
                      both=int((labels.sum(1)==2).sum()),neither=int((labels.sum(1)==0).sum()),
                      completions={m:sum(r["successes"][m] for r in group) for m in rows[0]["successes"]})
dump(HERE/(PHASE+"-depth-diagnostic.json"),dict(groups=summary,rows=rows))
print(summary)
