"""Fit on development branches, seal revised and exact-plan choices, then grade."""
import argparse
import sys
from collections import Counter

import numpy as np
from evidence import (DEV,TEST,OUT,OLD,HERE,ROOT,SHIFT,PLANS,SEEDS,archive_rows,choices,freeze,original,
                      previous,probe_dir,read,read_case,ridge,sha,standardized)
from package_run import shared_commands
sys.path.insert(0,str(HERE.with_name("near39_push_2026-11-25")))
from measurement import measure

SEAL=OUT/"sealed.json"
LIVE={"direct_start":("zero",False),"direct_contact":("zero",True),
      "forecast_start":("0",False),"forecast_same_images_contact":("0",True),
      "forecast_new_images":("16",False),"forecast_contact":("16",True)}
EXACT={"direct_start":("old_direct",False),"direct_contact":("old_direct",True),
       "forecast_start":("old_forecast",False),"forecast_contact":("old_forecast",True)}


def path_for(i,p,exact):
    if exact or p=="wide":
        return previous(i)/"rollouts/results"/f"{i}-{p}-0"
    return probe_dir(i) if i in DEV else OUT/f"trial{(1,4)[i%2]}/results"/f"{i}-{p}-0"


def physical(i,exact):
    labels=[]
    facts={}
    for p in PLANS:
        d=path_for(i,p,exact)
        r=read(d/"result.json")
        assert (r["seed"],r["side"],r["repeat"])==(i,p,0)
        f=measure(d/"clearance.npz",r)
        y=(1 if i%2 else -1)*1000*r["trace"][-1]["block"][1]
        np.testing.assert_allclose(75-abs(y),f["final_lane_mm"],rtol=0,atol=1e-9)
        labels.append([f["post_mm"],f["finish_mm"],y])
        facts[p]=dict(y_mm=y,post_mm=f["post_mm"],line_mm=f["finish_mm"],off=f["off_table"],hit=r["first_hit"])
    return np.asarray(labels),facts


def parity(i,grade=False):
    d=probe_dir(i)
    old=path_for(i,"wide",True)
    prior=read(old/"result.json")
    common=read(d/"prefix.json")
    assert common["trace"]==prior["trace"][:16]
    assert read(d/"setup.json")["initial"]==prior["initial"]
    tight,wide=(np.load(path_for(i,p,True)/"commands.npy") for p in PLANS)
    live_t=np.load(d/"plan-tight.npy")
    np.testing.assert_array_equal(np.load(d/"plan-wide.npy"),wide)
    np.testing.assert_array_equal(live_t,shared_commands(tight,wide))
    np.testing.assert_array_equal(live_t[:16],wide[:16])
    np.testing.assert_array_equal(live_t[32:],wide[32:])
    assert not np.array_equal(live_t[16:32],wide[16:32])
    if i in DEV or grade:
        new=path_for(i,"tight",False)
        assert read(new/"prefix.json")==common
        assert read(new/"result.json")["trace"][:16]==common["trace"]
        np.testing.assert_array_equal(np.load(new/"commands.npy"),live_t)
        for t in (0,12,14,16):
            with np.load(new/f"obs{t}.npz") as a,np.load(d/f"obs{t}.npz") as b:
                assert a.files==b.files and all(np.array_equal(a[k],b[k]) for k in a)
    return next((t["t"] for t in common["trace"] if t["push"]),None)


def replay(i):
    prefix="prepare" if i in DEV else "trial"
    new=OUT/f"{prefix}{(1,4)[i%2]}/results"/f"{i}-wide-0"
    old=path_for(i,"wide",True)
    assert read(new/"prefix.json")==read(probe_dir(i)/"prefix.json")
    assert read(new/"result.json")==read(old/"result.json")
    np.testing.assert_array_equal(np.load(new/"commands.npy"),np.load(old/"commands.npy"))
    for file in ("clearance.npz","obs0.npz","obs32.npz","obs96.npz"):
        with np.load(new/file) as a,np.load(old/file) as b:
            assert a.files==b.files
            for k in a:
                np.testing.assert_array_equal(a[k],b[k])


def anchor(r,key):
    if key=="zero":
        return np.zeros((1,2,3))
    return r[key] if key.startswith("old_") else r["anchors"][key]


def fit_apply(methods,train,test,y,z_train,z_test):
    predictions=[{} for _ in test]
    weights={}
    x=np.stack([r["x"] for r in train])
    xt=np.stack([r["x"] for r in test])
    for m,(key,contact) in methods.items():
        a=np.column_stack([x,z_train]) if contact else x
        b=np.column_stack([xt,z_test]) if contact else xt
        residual=y-np.stack([anchor(r,key).mean(axis=0) for r in train])
        weights[m]=ridge(a,residual)
        corrections=(b@weights[m]).reshape(-1,2,3)
        for pred,r,delta in zip(predictions,test,corrections):
            pred[m]=anchor(r,key)+delta
    return predictions,weights


def matched_archive(train,test,y,zt,zv,preds):
    # Preserve the original choices when contact information is turned off.
    # An innovation is the observed response minus its expectation from the starting geometry.
    x=np.stack([r["x"] for r in train])
    xv=np.stack([r["x"] for r in test])
    w=ridge(x,zt)
    inov=zt-x@w
    new=zv-xv@w
    weights={"expected_contact":w}
    for short,key in (("forecast","old_forecast"),("direct","old_direct")):
        residual=y-np.stack([anchor(r,key).mean(axis=0) for r in train])
        beta=np.linalg.solve(inov.T@inov+np.eye(inov.shape[1]),inov.T@residual.reshape(len(train),-1))
        weights[short]=beta.tolist()
        for r,pr,delta in zip(test,preds,(new@beta).reshape(-1,2,3)):
            pr[short+"_frozen"]=anchor(r,key)
            pr[short+"_frozen_contact"]=anchor(r,key)+delta
    return weights


def serial_history(r):
    return [float(v) if np.isfinite(v) else None for v in r["history"]]


def seal():
    assert read(OUT/"prepare-status.json")==read(OUT/"forecast-status.json")==[0,0]
    for gpu in (2,3):
        expected=[dict(seed=s,steps=5,frames=5 if s==195 else 6) for i in DEV+TEST if i%2==gpu-2
                  for plan_count in (1,2) for s in (195,*(SEEDS*plan_count))]
        assert read(OUT/f"predict{gpu}/calls.json")==expected
    for i in DEV+TEST:
        parity(i)
    for i in (4900,4915):
        replay(i)
    design=read(SHIFT/"development.json")
    archives=archive_rows()
    train=[read_case(i,archives[i],design) for i in DEV]
    test=[read_case(i,archives[i],design) for i in TEST]
    zt,zv,norm=standardized(train,test)
    values={}
    models={}
    for name,methods in [("live",LIVE),("exact",EXACT)]:
        y=np.stack([physical(i,name=="exact")[0] for i in DEV])
        values[name],models[name]=fit_apply(methods,train,test,y,zt,zv)
        if name=="exact":
            models["exact_unaltered_reference"]=matched_archive(train,test,y,zt,zv,values[name])
    rows={}
    for j,r in enumerate(test):
        out=dict(input_hashes=r["input_hashes"],external_hashes=r["external_hashes"],contact=serial_history(r),readable=r["readable"])
        for name in ("live","exact"):
            pred=values[name][j]
            out[name]=choices(pred)
            out[name+"_mean_components_mm"]={m:a.mean(axis=0).tolist() for m,a in pred.items()}
        orig=original.forecast_case(r["old"],design)
        for g in ("inner","outer"):
            for kind,key in (("forecast","side_tail"),("direct","direct_components")):
                assert out["exact"][g]["choices"][kind+"_frozen"]==orig["goals"][g]["choices"][key]
        rows[str(r["origin"])]=out
    files=[HERE/n for n in ("experiment.py","evidence.py","package_run.py","protocol.md")]
    files += [SHIFT/"development.json",SHIFT/"study.py",original.SEALED,OLD/"sealed-choices.json",
              previous(4900)/"sealed-choices.json"]
    dev_files=[probe_dir(i)/"result.json" for i in DEV]+[probe_dir(i)/"clearance.npz" for i in DEV]
    for i in DEV:
        for p in PLANS:
            dev_files += [path_for(i,p,True)/n for n in ("result.json","clearance.npz")]
    dev_hashes={}
    for r in train:
        for n,h in r["input_hashes"].items():
            dev_hashes[str((OUT/n).relative_to(ROOT))]=h
        dev_hashes.update(r["external_hashes"])
    freeze(SEAL,dict(manifest_sha256=sha(OUT/"manifest.json"),sources={str(p.relative_to(ROOT)):sha(p) for p in files+dev_files},
                  dev_input_hashes=dev_hashes,
                  development=list(DEV),normalization=norm,models=models,test=rows))
    print("Sealed",sha(SEAL),flush=True)


def compare(rows,a,b):
    switches,fixes,breaks=[],[],[]
    ds=[]
    for row in rows:
        net=0
        for g,v in row["goals"].items():
            pa,pb=v["choices"][a],v["choices"][b]
            val=int(v["success"][pa])-int(v["success"][pb])
            if pa!=pb:
                switches.append([row["origin"],g])
            if val:
                (fixes if val>0 else breaks).append([row["origin"],g])
            net+=val
        ds.append(net)
    probability=[1.]
    for part in np.array_split(np.array(ds).reshape(-1,2).sum(axis=1),2):
        frequency=np.bincount(part+4,minlength=9)/len(part)
        for _ in part:
            probability=np.convolve(probability,frequency)
    ci=(np.searchsorted(np.cumsum(probability),[.025,.975])-64)*100/64
    return dict(switches=switches,fixes=fixes,breaks=breaks,net=sum(ds),paired95_pp=ci.tolist())


def grade():
    assert read(OUT/"trial-status.json")==[0,0] and read(OUT/"receipt.json")["seal_sha256"]==sha(SEAL)
    s=read(SEAL)
    for n,h in {**s["sources"],**s["dev_input_hashes"]}.items():
        assert sha(ROOT/n)==h,n
    for i in (5003,5019):
        replay(i)
    result={}
    for cohort in ("live","exact"):
        rows=[]
        for i in TEST:
            pre=s["test"][str(i)]
            for n,h in pre["input_hashes"].items():
                assert sha(OUT/n)==h
            for n,h in pre["external_hashes"].items():
                assert sha(ROOT/n)==h
            touch=parity(i,True)
            actual,facts=physical(i,cohort=="exact")
            goals={}
            for g,c in (("inner",60),("outer",70)):
                ok={p:f["hit"] is None and not f["off"] and f["line_mm"]>0 and abs(f["y_mm"]-c)<5 for p,f in facts.items()}
                goals[g]=dict(success=ok,choices={**pre[cohort][g]["choices"],"goal_rule":"tight" if g=="inner" else "wide"})
            errs={m:abs(actual[:,2]-np.asarray(y)[:,2]).tolist() for m,y in pre[cohort+"_mean_components_mm"].items()}
            rows.append(dict(origin=i,first_probe_touch=touch,physical=facts,goals=goals,final_y_error_mm=errs))
        methods=rows[0]["goals"]["inner"]["choices"]
        by_method={m:sum(v["success"][v["choices"][m]] for r in rows for v in r["goals"].values()) for m in methods}
        pairs=[("direct_contact","direct_start"),("forecast_contact","forecast_start"),("forecast_contact","direct_contact")]
        pairs+=([("forecast_same_images_contact","forecast_start"),("forecast_contact","forecast_same_images_contact"),
                 ("forecast_contact","forecast_new_images")] if cohort=="live" else
                [("forecast_frozen_contact","forecast_frozen"),("direct_frozen_contact","direct_frozen")])
        result[cohort]=dict(rows=rows,completed=by_method,
            attainable=sum(any(v["success"].values()) for r in rows for v in r["goals"].values()),
            patterns={g:dict(Counter("both" if all(r["goals"][g]["success"].values()) else next((p for p in PLANS if r["goals"][g]["success"][p]),"neither") for r in rows)) for g in ("inner","outer")},
            errors_mm={m:float(np.mean([r["final_y_error_mm"][m] for r in rows])) for m in rows[0]["final_y_error_mm"]},
            comparisons={a+"_vs_"+b:compare(rows,a,b) for a,b in pairs})
    freeze(HERE/"results.json",dict(seal_sha256=sha(SEAL),**result))
    for k,r in result.items():
        print(k,r["attainable"],r["completed"])
        for i in (5003,5019):
            v=r["rows"][i-5000]["goals"]["outer"]
            print(i,v)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("seal","grade"))
    (seal if parser.parse_args().phase=="seal" else grade)()
