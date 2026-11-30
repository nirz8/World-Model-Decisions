"""Prespecify the challenge region, interpolate development cells and seal direct rivals."""
from pathlib import Path
import itertools
import sys
import numpy as np
from scipy.stats import qmc
from evaluate import HERE,read,dump
from late_evaluate import OPTIONS,truth
from forecast_scores import paired

PHASE="late-challenge"
LOW=np.array([22.,-1.,-22.]);HIGH=np.array([25.,7.,-9.])

def point(row):
    return np.array([row[k] for k in ("side_mm","depth_mm","height_mm")])

def grid():
    r=read(HERE/"right-contact-results.json")["records"]
    out={}
    for x in r:
        key=(x["lateral_mm"],x["depth_mm"],x["height_mm"])
        out[key]=np.array([[float(x[p]["first_success"] is not None),x[p]["peak"],x[p]["opening32"]] for p in OPTIONS])
        cell=HERE.parents[1]/"outputs/cabinet_grid_2026-11-29/results"/str(x["cell"])/"6302"
        end64=[read(cell/p/"result.json")["trace"][64]["opening"] for p in OPTIONS]
        out[key]=np.column_stack([out[key],end64])
    assert len(out)==12
    return out

def interpolate(tab,pt):
    lo=LOW.copy();hi=HIGH.copy()
    if pt[1]<=3.:hi[1]=3.
    else:lo[1]=3.
    frac=(pt-lo)/(hi-lo);assert np.min(frac)>-1e-8 and np.max(frac)<1+1e-8
    val=np.zeros((2,4))
    for bit in itertools.product((False,True),repeat=3):
        key=tuple(np.where(bit,hi,lo));w=np.prod(np.where(bit,frac,1-frac))
        val+=w*tab[key]
    return val

def manifest():
    tab=grid()
    uniform=qmc.LatinHypercube(d=3,seed=691129).random(12)
    pool=qmc.LatinHypercube(d=3,seed=691130).random(1024)
    ranked=[]
    for j,u in enumerate(pool):
        v=interpolate(tab,LOW+(HIGH-LOW)*u);d=(v[0]-v[1])[:2]
        ranked.append((-(d[0]*d[1]<0).item(),abs(d[0]),j))
    selected=[]
    for _,_,j in sorted(ranked):
        if all(np.linalg.norm(pool[j]-u)>=.12 for u in [*uniform,*selected]):
            selected.append(pool[j])
            if len(selected)==12:break
    assert len(selected)==12
    rows=[]
    for i,(half,u) in enumerate([*(("uniform",u) for u in uniform),*(("boundary",u) for u in selected)]):
        side,depth,height=np.round(LOW+u*(HIGH-LOW),4)
        rows.append(dict(seed=6900+i,fixture="right",side_mm=float(side),depth_mm=float(depth),
                         height_mm=float(height),lead_scale=.45,half=half))
    dump(HERE/(PHASE+".json"),rows)
    print("Assigned",len(rows),"fresh right-cabinet starts")

def seal():
    tab=grid();direct=read(HERE/(PHASE+"-choices.json"));rows={}
    for case in read(HERE/(PHASE+".json")):
        k=str(case["seed"]);d=direct[k];v=interpolate(tab,point(case));gap=v[0]-v[1]
        def choose(val,tie):
            return tie if abs(val)<=1e-12 else OPTIONS[int(val<0)]
        peak=choose(gap[1],d["direct"])
        rows[k]=dict(sha=d["sha"],half=case["half"],values=v.tolist(),grid_direct=choose(gap[0],peak),
                     grid_peak=peak,grid32=choose(gap[2],d["direct"]),grid64=choose(gap[3],d["direct"]))
    dump(HERE/(PHASE+"-grid-choices.json"),rows)
    print("Sealed matched interpolation controls",len(rows))

def grade():
    rows=read(HERE/(PHASE+"-grid-choices.json"));f=read(HERE/(PHASE+"-forecast-choices.json"))
    proj=read(HERE/(PHASE+"-projection-choices.json"));ids=list(rows);y=np.stack([truth(int(k))[0] for k in ids])
    choices={m:[rows[k][m] for k in ids] for m in ("grid_direct","grid_peak","grid32","grid64")}
    choices.update({m:[f[k][m]["choice"] for k in ids] for m in ("five","corrected","no_generated")})
    choices["direct"]=[f[k]["direct"] for k in ids]
    for m in ("cosmos32","cosmos64","geometry32","geometry64"):
        choices[m]=[proj[k][m]["choice"] for k in ids]
    outcomes={m:y[np.arange(len(y)),[OPTIONS.index(v) for v in vv]] for m,vv in choices.items()}
    info={}
    for group in ("all","uniform","boundary"):
        mask=np.array([group=="all" or rows[k]["half"]==group for k in ids])
        reports={}
        for a,b in (("five","direct"),("corrected","direct"),("corrected","no_generated"),("corrected","grid_direct"),
                    ("grid64","grid_direct"),("grid64","grid32"),("cosmos64","direct"),("cosmos64","geometry64")):
            reports[a+"_vs_"+b]=paired(outcomes[a][mask],outcomes[b][mask])
        info[group]=dict(n=int(mask.sum()),attainable=int(y[mask].max(1).sum()),fixed=y[mask].sum(0).astype(int).tolist(),
                         sole=(y[mask]*(y[mask].sum(1)==1)[:,None]).sum(0).astype(int).tolist(),
                         completions={m:int(v[mask].sum()) for m,v in outcomes.items()},comparisons=reports)
    dump(HERE/(PHASE+"-grid-results.json"),info)
    print(info["all"]["completions"])
if __name__=="__main__":
    {"manifest":manifest,"seal":seal,"grade":grade}[sys.argv[1]]()
