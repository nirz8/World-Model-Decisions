"""Freeze equal-information forecasts to two time horizons and grade each matched choice."""
import sys
import numpy as np
from evaluate import HERE,read,dump
from forecast_scores import interval,paired
from late_evaluate import BANK,OPTIONS,current
from late_forecast_scores import regression

def hinge(ids,step):
    return np.array([[read(BANK/str(s)/p/"result.json")["trace"][step]["opening"] for p in OPTIONS] for s in ids])

def seal(phase):
    trids,train=current("late-development");ids,items=current(phase)
    development=read(HERE/"late-development-forecast-readout.json")
    test=read(HERE/(phase+"-forecast-readout.json"));base=read(HERE/(phase+"-choices.json"))
    initial=np.array([np.mean(development[str(s)]["physical"]["5"],axis=0) for s in trids])
    test_initial=np.array([np.mean(test[str(s)]["physical"]["5"],axis=0) for s in ids])
    center=lambda values:np.repeat(values[:,:,None],3,axis=2)
    rows={str(s):dict(sha=base[str(s)]["sha"],direct=base[str(s)]["direct"]) for s in ids}
    for step in (32,64):
        y=hinge(trids,step)
        forecasts={"cosmos":test_initial[:,:,0]+regression(train,items,center(y-initial[:,:,0]))[:,:,0],
                   "geometry":regression(train,items,center(y))[:,:,0]}
        for method,predictions in forecasts.items():
            key=method+str(step)
            for sid,props in zip(ids,predictions):
                k=str(sid);gap=float(props[0]-props[1])
                fallback=method=="cosmos" and test[k]["missing"]
                choice=base[k]["direct"] if gap==0 or fallback else OPTIONS[int(gap<0)]
                rows[k][key]=dict(prediction=props.tolist(),gap=gap,choice=choice)
    # A separate implementation of the 32-command projection must match the registered correction exactly.
    control=read(HERE/(phase+"-forecast-choices.json"))
    for k,row in rows.items():
        for name,correction in (("cosmos32","corrected"),("geometry32","no_generated")):
            np.testing.assert_allclose(row[name]["prediction"],np.array(control[k][correction]["properties"])[:,0],atol=1e-12,rtol=0)
            assert row[name]["choice"]==control[k][correction]["progress_choice"]
    dump(HERE/(phase+"-projection-choices.json"),rows)
    print("Sealed two forecast horizons for",len(rows),"origins")

def grade(phase):
    rows=read(HERE/(phase+"-projection-choices.json"));ids=[int(k) for k in rows];idx=np.arange(len(ids))
    y=np.array([[read(BANK/str(s)/p/"result.json")["first_success"] is not None for p in OPTIONS] for s in ids],int)
    actual={t:np.subtract(*hinge(ids,t).T) for t in (32,64)}
    vm={m:np.array([OPTIONS.index(rows[str(s)][m]["choice"]) for s in ids]) for m in ("cosmos32","cosmos64","geometry32","geometry64")}
    vm["direct"]=np.array([OPTIONS.index(rows[str(s)]["direct"]) for s in ids])
    for t,g in actual.items():
        vm["actual"+str(t)]=np.where(g==0,vm["direct"],(g<0).astype(int))
    u={k:y[idx,v] for k,v in vm.items()};err={};stats={}
    for m in ("cosmos32","cosmos64","geometry32","geometry64"):
        pred=np.array([rows[str(s)][m]["gap"] for s in ids])
        err[m]=abs(pred-actual[64])*100
        stats[m]=dict(gap_mae_own_horizon_points=float(abs(pred-actual[int(m[-2:])]).mean()*100),
                      gap_mae_64_points=float(err[m].mean()))
    comp={}
    for a,b in (("cosmos64","cosmos32"),("geometry64","geometry32"),("cosmos64","geometry64"),
                ("cosmos64","direct"),("geometry64","direct"),("actual64","actual32"),("actual64","direct")):
        d=paired(u[a],u[b]);d["changed_choices"]=int((vm[a]!=vm[b]).sum())
        if a in err and b in err:
            diff=err[b]-err[a]
            d.update(step64_gap_error_reduction_points=float(diff.mean()),paired_95_gap_error_reduction=interval(diff),
                     starts_improved=int((diff>0).sum()))
        comp[a+"_vs_"+b]=d
    result=dict(n=len(ids),attainable=int(y.max(1).sum()),physical=stats,completions={m:int(q.sum()) for m,q in u.items()},
                comparisons=comp)
    dump(HERE/(phase+"-projection-results.json"),result)
    print(result["completions"])
if __name__=="__main__":
    {"seal":seal,"grade":grade}[sys.argv[1]](sys.argv[2])
