"""Confirm the registered physical forecast comparison on 64 fresh cabinet decisions."""
import sys
import numpy as np
from scipy.special import expit
from scipy.stats import qmc, binomtest
from evaluate import HERE,dump,read
from forecast_scores import paired
from late_evaluate import BANK,FIT,OPTIONS,current,image_pairs,sensor,score,truth
from right_challenge import LOW,HIGH,grid,interpolate,point

PHASE="late-right-confirmation"

def manifest():
    tab=grid();unif=qmc.LatinHypercube(d=3,seed=701129).random(32);pool=qmc.LatinHypercube(d=3,seed=701130).random(4096)
    order=[]
    for j,u in enumerate(pool):
        v=interpolate(tab,LOW+(HIGH-LOW)*u);d=(v[0]-v[1])[:2]
        order.append((-(d[0]*d[1]<0).item(),abs(d[0]),j))
    picked=[]
    for _,_,j in sorted(order):
        if all(np.linalg.norm(pool[j]-u)>=.12 for u in [*unif,*picked]):
            picked.append(pool[j])
            if len(picked)==32:break
    assert len(picked)==32
    rows=[]
    for i,u in enumerate([*unif,*picked]):
        side,depth,height=np.round(LOW+(HIGH-LOW)*u,4)
        rows.append(dict(seed=7000+i,fixture="right",side_mm=float(side),depth_mm=float(depth),
                         height_mm=float(height),lead_scale=.45,half="uniform" if i<32 else "boundary"))
    old=read(HERE/"late-challenge.json")
    assert not {tuple(point(r)) for r in old}&{tuple(point(r)) for r in rows}
    dump(HERE/(PHASE+".json"),rows)
    print("Assigned",len(rows),"untouched starts")

def parameters():
    tab=grid();ids,items=current(PHASE);cases=read(HERE/(PHASE+".json"));direct=read(HERE/(PHASE+"-choices.json"))
    values=np.stack([interpolate(tab,point(c)) for c in cases]);pk=expit((values[:,:,1]-.9)/.05)
    base=values[:,:,0].copy()
    for j,s in enumerate(ids):
        if abs(base[j,0]-base[j,1])<=1e-12:
            base[j,:]=base[j].mean()
            peak=values[j,:,1];side=OPTIONS.index(direct[str(s)]["direct"]) if abs(peak[0]-peak[1])<=1e-12 else int(peak.argmax())
            base[j,side]+=1e-10
        if pk[j,0]==pk[j,1]:
            pk[j,OPTIONS.index(direct[str(s)]["direct"])]+=1e-10
    return ids,items,values,{"binary":base,"peak":pk}

def seal_grid():
    ids,items,v,heads=parameters();broad=read(HERE/(PHASE+"-choices.json"));out={}
    for j,s in enumerate(ids):
        chosen=lambda a:OPTIONS[int(a.argmax())] if abs(a[0]-a[1])>1e-12 else broad[str(s)]["direct"]
        out[str(s)]=dict(sha=items[j]["sha"],values=v[j].tolist(),grid32=chosen(v[j,:,2]),grid64=chosen(v[j,:,3]),
                         binary=OPTIONS[int(heads["binary"][j].argmax())],peak=OPTIONS[int(heads["peak"][j].argmax())])
    dump(HERE/(PHASE+"-grid-choices.json"),out)

def seal_augmented():
    ids,items,values,heads=parameters();raw=read(HERE/(PHASE+"-forecast-readout.json"))
    fcast=read(HERE/(PHASE+"-forecast-choices.json"));out={}
    with np.load(FIT) as f:
        cp=sensor(f["images_copied"],f["physical"],image_pairs(PHASE,ids,items,True));wc,wr=f["w_copied"],f["w_recorded"]
    for j,s in enumerate(ids):
        k=str(s);v=fcast[k];images=np.array(raw[k]["physical"]["5"])
        prop={"current":(wc,cp[j:j+1]),"five":(wr,images),"exchanged":(wr,images[:,::-1])}
        prop.update({m:(wr,np.array(v[m]["properties"])[None]) for m in ("corrected","corrected_exchanged","no_generated")})
        row=dict(sha=items[j]["sha"])
        for name,ds in heads.items():
            block={"direct":OPTIONS[int(ds[j].argmax())]}
            for m,(head,q) in prop.items():
                margins=score(head,np.tile(ds[j],(len(q),1)),q,[items[j]["fixture"]]*len(q))
                block[m]=block["direct"] if v["missing"] and m not in ("current","no_generated") else OPTIONS[int(margins.mean()<0)]
            row[name]=block
        out[k]=row
    dump(HERE/(PHASE+"-augmented-grid-choices.json"),out)

def strat_interval(x,arms):
    rng=np.random.default_rng(702129);x=np.asarray(x);groups=[x[arms==a] for a in np.unique(arms)]
    means=np.zeros(40000)
    for g in groups:
        means+=g[rng.integers(0,len(g),(len(means),len(g)))].sum(1)/len(x)
    return np.quantile(means,[.025,.975]).tolist()

def grade():
    ids,items,values,heads=parameters();gr=read(HERE/(PHASE+"-grid-choices.json"));aug=read(HERE/(PHASE+"-augmented-grid-choices.json"))
    broad=read(HERE/(PHASE+"-forecast-choices.json"));cases=read(HERE/(PHASE+".json"));arms=np.array([r["half"] for r in cases])
    outcomes,phys,_=map(np.stack,zip(*(truth(s) for s in ids)))
    actual64=np.array([[read(BANK/str(s)/p/"result.json")["trace"][64]["opening"] for p in OPTIONS] for s in ids])
    diff=lambda q:q[:,0]-q[:,1]
    gt=diff(actual64);e={t:abs(diff(values[:,:,j])-gt)*100 for t,j in ((32,2),(64,3))}
    choice={name:np.array([OPTIONS.index(gr[str(s)][name]) for s in ids]) for name in ("grid32","grid64","binary","peak")}
    for name in ("binary","peak"):
        for m in ("current","five","exchanged","corrected","corrected_exchanged","no_generated"):
            choice[name+"_"+m]=np.array([OPTIONS.index(aug[str(s)][name][m]) for s in ids])
    choice["broad"]=np.array([OPTIONS.index(broad[str(s)]["direct"]) for s in ids])
    choice["broad_five"]=np.array([OPTIONS.index(broad[str(s)]["five"]["choice"]) for s in ids])
    choice["broad_corrected"]=np.array([OPTIONS.index(broad[str(s)]["corrected"]["choice"]) for s in ids])
    with np.load(FIT) as f:
        recorded=sensor(f["images_recorded"],f["physical"],image_pairs(PHASE,ids,items,False))
        for name,ds in heads.items():
            for k,v in (("recorded",recorded),("exact",phys)):
                choice[name+"_"+k]=(score(f["w_recorded"],ds,v,[s["fixture"] for s in items])<0).astype(int)
    fallback=choice["broad"]
    for t,v in ((32,phys[:,:,0]),(64,actual64)):
        z=diff(v);choice["actual"+str(t)]=np.where(z==0,fallback,(z<0).astype(int))
    util={k:outcomes[np.arange(len(ids)),v] for k,v in choice.items()}
    reports={}
    comparisons=[("grid64","grid32"),("grid64","binary"),("grid64","peak"),("broad_five","broad")]
    for n in ("binary","peak"):
        comparisons.extend([(n+"_five",n),(n+"_five",n+"_exchanged"),(n+"_five",n+"_current"),
                            (n+"_corrected",n),(n+"_corrected",n+"_no_generated"),(n+"_recorded",n),(n+"_exact",n)])
    for group in ("all","uniform","boundary"):
        mask=np.repeat(True,len(ids)) if group=="all" else arms==group;grade_y=outcomes[mask];metrics={}
        for a,b in comparisons:
            dd=util[a][mask]-util[b][mask];m=paired(util[a][mask],util[b][mask])
            m["changed_choices"]=int((choice[a][mask]!=choice[b][mask]).sum());m["stratified_95_gain_points"]=[100*x for x in strat_interval(dd,arms[mask])]
            n=m["fixed"]+m["broken"];m["paired_exact_p"]=float(binomtest(m["fixed"],n).pvalue) if n else 1.
            metrics[a+"_vs_"+b]=m
        reduction=e[32][mask]-e[64][mask]
        reports[group]=dict(n=int(mask.sum()),attainable=int(grade_y.max(1).sum()),sole=(grade_y*(grade_y.sum(1)==1)[:,None]).sum(0).astype(int).tolist(),
                            both=int((grade_y.sum(1)==2).sum()),neither=int((grade_y.sum(1)==0).sum()),fixed=grade_y.sum(0).astype(int).tolist(),
                            completions={k:int(v[mask].sum()) for k,v in util.items()},
                            gap_mae32_to_actual64_points=float(e[32][mask].mean()),gap_mae64_to_actual64_points=float(e[64][mask].mean()),
                            mean_error_reduction_points=float(reduction.mean()),stratified_error_reduction_95=strat_interval(reduction,arms[mask]),
                            starts_with_improved_prediction=int((reduction>0).sum()),comparisons=metrics)
    reports["records"]=[dict(seed=s,half=arms[i],actual=outcomes[i].astype(int).tolist(),actual64_gap=float(gt[i]),
                        error32_points=float(e[32][i]),error64_points=float(e[64][i]),choices={k:OPTIONS[v[i]] for k,v in choice.items()}) for i,s in enumerate(ids)]
    dump(HERE/(PHASE+"-confirmation-results.json"),reports)
    print("Independent confirmation",reports["all"]["completions"])
if __name__=="__main__":
    {"manifest":manifest,"grid":seal_grid,"augment":seal_augmented,"grade":grade}[sys.argv[1]]()
