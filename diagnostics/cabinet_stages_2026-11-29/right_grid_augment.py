"""Give the same frozen future reader to the direct chooser that knows the local depth rule."""
import sys
import numpy as np
from evaluate import HERE,read,dump
from forecast_scores import paired
from late_evaluate import FIT,OPTIONS,current,image_pairs,sensor,score,truth
from right_challenge import PHASE

def base():
    ids,items=current(PHASE)
    grid=read(HERE/(PHASE+"-grid-choices.json"))
    d=[]
    for s in ids:
        z=grid[str(s)];u=np.array(z["values"])[:,0].copy()
        if abs(u[0]-u[1])<=1e-12:
            u[:]=u.mean()
            u[OPTIONS.index(z["grid_direct"])]+=1e-10
        assert OPTIONS[int(u.argmax())]==z["grid_direct"]
        d.append(u)
    return ids,items,np.stack(d),grid

def seal():
    ids,items,d,grid=base()
    pred=read(HERE/(PHASE+"-forecast-choices.json"));raw=read(HERE/(PHASE+"-forecast-readout.json"))
    rows={}
    with np.load(FIT) as f:
        control=sensor(f["images_copied"],f["physical"],image_pairs(PHASE,ids,items,True))
        w,copy=f["w_recorded"],f["w_copied"]
    for i,s in enumerate(ids):
        k=str(s);v=pred[k]
        img=np.array(raw[k]["physical"]["5"])
        sets={"current":(copy,control[i:i+1]),"five":(w,img),"exchanged":(w,img[:,::-1])}
        for name in ("corrected","corrected_exchanged","no_generated"):
            sets[name]=(w,np.array(v[name]["properties"])[None])
        r=dict(sha=grid[k]["sha"],grid_direct=grid[k]["grid_direct"],original_scores=d[i].tolist())
        for m,(head,data) in sets.items():
            margins=score(head,np.tile(d[i],(len(data),1)),data,[items[i]["fixture"]]*len(data))
            choose=OPTIONS[int(margins.mean()<0)]
            r[m]=dict(margin=float(margins.mean()),choice=r["grid_direct"] if v["missing"] and m not in ("current","no_generated") else choose)
        rows[k]=r
    dump(HERE/(PHASE+"-augmented-grid-choices.json"),rows)
    print("Sealed generated and current evidence on the same depth-informed direct scores",len(ids))

def grade():
    ids,items,d,_=base();rows=read(HERE/(PHASE+"-augmented-grid-choices.json"));frozen=read(HERE/(PHASE+"-grid-choices.json"))
    y=np.stack([truth(s)[0] for s in ids])
    with np.load(FIT) as f:
        real=sensor(f["images_recorded"],f["physical"],image_pairs(PHASE,ids,items,False))
        mr=score(f["w_recorded"],d,real,[i["fixture"] for i in items])
    c={m:np.array([OPTIONS.index(rows[str(s)][m]["choice"]) for s in ids]) for m in ("current","five","exchanged","corrected","corrected_exchanged","no_generated")}
    c["direct"]=d.argmax(1);c["recorded"]=(mr<0).astype(int)
    u={m:y[np.arange(len(ids)),v] for m,v in c.items()}
    result={}
    for half in ("all","uniform","boundary"):
        mask=np.array([half=="all" or frozen[str(s)]["half"]==half for s in ids])
        pairs={}
        for a,b in (("five","direct"),("five","current"),("five","exchanged"),("corrected","direct"),
                    ("corrected","current"),("corrected","no_generated"),("corrected","corrected_exchanged"),("recorded","direct")):
            p=paired(u[a][mask],u[b][mask]);p["changed_choices"]=int((c[a][mask]!=c[b][mask]).sum());pairs[a+"_vs_"+b]=p
        result[half]=dict(n=int(mask.sum()),attainable=int(y[mask].max(1).sum()),
                          completions={m:int(v[mask].sum()) for m,v in u.items()},comparisons=pairs)
    dump(HERE/(PHASE+"-augmented-grid-results.json"),result)
    print("Grid-informed chooser and frozen evidence",result["all"]["completions"])
if __name__=="__main__":
    {"seal":seal,"grade":grade}[sys.argv[1]]()
