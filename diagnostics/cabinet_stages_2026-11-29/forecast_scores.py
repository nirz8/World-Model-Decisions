"""Seal matched Cosmos choices before outcomes, then grade physical decisions and forecast errors."""
import argparse
import json

import numpy as np
from scipy.stats import beta
from chooser import ROUTES, corrected, image_features, targets
from evaluate import BANK,FIT,HERE,VISION,collect,direct_from_fit,dump,read,read_phys,sha


def samples(directory,seed,steps,item,source):
    result=[]
    unreadable=False
    for s in (305,306,307):
        pair=[]
        for route in ROUTES:
            path=directory/f"{seed}-{route}-d{steps}-s{s}.npz"
            if not path.exists():
                raise FileNotFoundError(path)
            with np.load(path) as z:
                assert int(z["steps"])==steps and int(z["seed"])==s and float(z["error"])<=1e-6
                with np.load(source/"plans.npz") as plans:
                    np.testing.assert_array_equal(z["commands"],plans[route][:32])
                img=z["decoded"]
                valid=img.shape==(3,224,224,3) and img.dtype==np.uint8
                if valid:
                    valid=all(float(view.std())>=6. for view in img)
                unreadable |= not valid
                pair.append(image_features(img if valid else item["copied"],item["copied"]))
        result.append(pair)
    return np.array(result),unreadable


def seal(phase):
    seeds,items=collect(phase)
    direct_receipt=read(HERE/(phase+"-choices.json"))
    folder=VISION/("predict-"+phase+"-current")
    rows={}
    with np.load(FIT) as fit:
        direct=direct_from_fit(fit,items)
        for i,(seed,item) in enumerate(zip(seeds,items)):
            entry=direct_receipt[str(seed)]
            np.testing.assert_allclose(direct[i],entry["direct_scores"],rtol=0,atol=1e-12)
            before=BANK/str(seed)/("prepare" if (BANK/str(seed)/"prepare/before.json").exists() else "keep")
            row=dict(sha=item["sha"],fit_sha=sha(FIT),direct=entry["direct"],current=entry["current_only"])
            for k in (1,5):
                x,missing=samples(folder,seed,k,item,before)
                prop=read_phys(fit["images_recorded"],fit["truth"],x)
                ds=np.repeat(direct[i:i+1],3,axis=0)
                fixtures=[item["fixture"]]*3
                own=corrected(ds,prop,fixtures,fit["w_recorded"])
                swap=corrected(ds,prop[:,::-1],fixtures,fit["w_recorded"])
                selected=lambda scores: entry["direct"] if missing else ROUTES[int(scores.mean()<0)]
                row[str(k)]=dict(own=selected(own),exchanged=selected(swap),unreadable=missing,
                                 sample_margins=own.tolist(),exchanged_margins=swap.tolist(),
                                 opening_and_grip=prop.tolist())
            rows[str(seed)]=row
    dump(HERE/(phase+"-forecast-choices.json"),rows)
    print("Sealed",phase,len(rows),"paired forecast choices")


def interval(values):
    a=np.asarray(values)
    rng=np.random.default_rng(110729)
    means=a[rng.integers(0,len(a),(30000,len(a)))].mean(axis=1)
    return list(map(float,np.quantile(means,[.025,.975])))


def paired(a,b):
    d=np.asarray(a)-np.asarray(b)
    fixed=int((d>0).sum());broken=int((d<0).sum());n=len(d)
    def bounds(k):
        lo=0. if k==0 else float(beta.ppf(.0125,k,n-k+1))
        hi=1. if k==n else float(beta.ppf(.9875,k+1,n-k))
        return lo,hi
    f,b=bounds(fixed),bounds(broken)
    return dict(fixed=fixed,broken=broken,net=int(d.sum()),
                paired_conservative_95_points=[100*(f[0]-b[1]),100*(f[1]-b[0])],
                gain_points=float(100*d.mean()),paired_bootstrap_interval_points=[100*x for x in interval(d)])


def grade(phase):
    rows=read(HERE/(phase+"-forecast-choices.json"))
    labels=[];truth=[];choices={k:[] for k in ("direct","current","one","five","one_exchanged","five_exchanged")}
    predictions={k:[] for k in ("one","five")}
    for sid,r in rows.items():
        labels_i,physical=targets(BANK,int(sid),166)
        labels.append(labels_i);truth.append(physical[0,0]-physical[1,0])
        for name in ("direct","current"):
            choices[name].append(ROUTES.index(r[name]))
        for k,name in (("1","one"),("5","five")):
            choices[name].append(ROUTES.index(r[k]["own"]))
            choices[name+"_exchanged"].append(ROUTES.index(r[k]["exchanged"]))
            opens=np.asarray(r[k]["opening_and_grip"])[:,:,0].mean(axis=0)
            predictions[name].append(opens[0]-opens[1])
    labels=np.array(labels);truth=np.array(truth);n=len(rows)
    utilities={k:labels[np.arange(n),v].astype(int) for k,v in choices.items()}
    errors={k:abs(np.asarray(v)-truth) for k,v in predictions.items()}
    diff=errors["one"]-errors["five"]
    result=dict(n=n,attainable=int(labels.max(1).sum()),sole_winner=int((labels.sum(1)==1).sum()),
                completions={k:int(u.sum()) for k,u in utilities.items()},
                five_vs_direct=paired(utilities["five"],utilities["direct"]),
                one_vs_direct=paired(utilities["one"],utilities["direct"]),
                five_vs_one=paired(utilities["five"],utilities["one"]),
                five_vs_current=paired(utilities["five"],utilities["current"]),
                five_vs_exchanged=paired(utilities["five"],utilities["five_exchanged"]),
                gap_mae={k:float(v.mean()) for k,v in errors.items()},mean_error_reduction=float(diff.mean()),
                error_reduction_interval=interval(diff),steps_changed_choices=int(np.count_nonzero(
                    np.asarray(choices["one"])!=choices["five"])),
                direct_five_disagreements=int(np.count_nonzero(np.asarray(choices["direct"])!=choices["five"])),
                fallback={k:sum(r[k]["unreadable"] for r in rows.values()) for k in ("1","5")})
    dump(HERE/(phase+"-forecast-results.json"),result)
    print(json.dumps(result))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("seal","grade"))
    p.add_argument("phase")
    args=p.parse_args()
    (seal if args.action=="seal" else grade)(args.phase)
