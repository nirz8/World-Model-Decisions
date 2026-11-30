"""Fit matched pose and direct-outcome regressions using the archived 39 mm grid."""
import copy
from pathlib import Path
import sys

import numpy as np
from package import HERE,ROOT,OLD,OUT,STARTS,sha

LEGACY=HERE.with_name("paired_push_prediction_2026-11-25")
NEAR=HERE.with_name("near39_push_2026-11-25")
sys.path.insert(0,str(LEGACY))
import forecast
from forecast import PLANS,SEEDS,block,best,freeze,read,score
from choice import pose_after

MODELS={"symmetric":("both",False),"side":("both",True),
        "symmetric_command":("command_fit",False),"side_command":("command_fit",True)}


def features(entry, side):
    # Archived features encode reflected yaw / 20 degrees and separation at an 8 mm scale.
    x=np.array([1.,entry["features"][2],entry["features"][3]*8/5])
    return np.r_[x,entry["sign"]*x] if side else x


def ridge(x,y):
    x=np.array(x); target=np.asarray(y).reshape(len(x),-1)
    penalty=np.eye(x.shape[1]);penalty[0,0]=0
    return np.linalg.solve(x.T@x+penalty,x.T@target).tolist()


def targets(routes,sg):
    aux=[];poses=[]
    for r in routes:
        poses.append(block(r["endpoint"]["truth"],sg))
        start=block(r["initial"]["truth"],sg)[1]
        assert r["first_touch"] is not None
        aux.append([r["first_touch"],1000*(sg*r["trace"][17]["block"][1]-start)])
    return np.array(poses), np.array(aux)


def development():
    bank=read(OLD/"sealed-choices.json")
    labels=read(NEAR/"results.json")
    assert labels["seal"]["seal_sha256"]==sha(OLD/"sealed-choices.json")
    data=[]
    for e,r in zip(bank["rows"],labels["rows"],strict=True):
        i=e["origin"];assert i==r["origin"] and 4800<=i<=4815
        routes=[read(OLD/"rollouts/results"/f"{i}-{p}-0"/"result.json") for p in PLANS]
        true,aux=targets(routes,e["sign"])
        diff=int(routes[1]["success"])-int(routes[0]["success"])
        margin=r["margin_wide_minus_tight_mm"]
        data.append((e,true,aux,[diff,margin]))
    return data


def train(data):
    entries=[v[0] for v in data]
    weights={}
    for name,(base,with_side) in MODELS.items():
        residual=[]
        for e,truth,_,_ in data:
            samples=[]
            for s in e["samples"]:
                b=np.array([block(m,e["sign"]) for m in s["poses"][base]])
                delta=truth-b
                delta[:,2]=np.arctan2(np.sin(delta[:,2]),np.cos(delta[:,2]))
                samples.append(delta)
            residual.append(np.mean(samples,axis=0))
        weights[name]=ridge([features(e,with_side) for e in entries],residual)
    for key,side in [("sym_contact",False),("side_contact",True)]:
        weights[key]=ridge([features(e,side) for e in entries],[a[2] for a in data])
    weights["direct"]=ridge([features(e,True) for e in entries],[a[3] for a in data])
    return weights


def predict(entry,weights):
    e=copy.deepcopy(entry)
    if not e["samples"]:
        e["choices"].update(dict.fromkeys((*MODELS,"wrong_side","direct_binary","direct_margin","angle"),"tight"))
        return e
    for name,(base,with_side) in {**MODELS,"wrong_side":("both",True)}.items():
        # A negative control supplies the opposite side only to the learned side terms.
        # The observed landmarks, commands, raw images, coordinates and scorer stay fixed.
        feature_source={**e,"sign":-e["sign"]} if name=="wrong_side" else e
        coefficients=weights["side" if name=="wrong_side" else name]
        dy=(features(feature_source,with_side)@coefficients).reshape(2,3)*[1,e["sign"],e["sign"]]
        for s in e["samples"]:
            # Preserve the original common fallback whenever the generated image is unreadable.
            pose=[pose_after(m,delta).tolist() if base=="command_fit" or valid else m
                  for m,delta,valid in zip(s["poses"][base],dy,s["readable"])]
            s["poses"][name]=pose
            s["scores"][name]=[score(p,e["initial"][2]) for p in pose]
        sc=np.mean([s["scores"][name] for s in e["samples"]],axis=0).tolist()
        e["scores"][name]=sc;e["choices"][name]=best(dict(zip(PLANS,sc)))
    direct=features(e,True)@weights["direct"]
    e["direct_predictions"]=direct.tolist()
    for key,v in zip(("direct_binary","direct_margin"),direct):
        e["choices"][key]="wide" if v>0 else "tight"
    e["choices"]["angle"]="wide" if e["features"][2]<0 else "tight"
    e["contact_predictions"]={k:(features(e,side)@weights[k]).reshape(2,2).tolist()
                              for k,side in (("sym_contact",False),("side_contact",True))}
    return e


def mirror_gap(a,b,method):
    def y(e):
        return e["sign"]*1000*np.mean([np.asarray(s["poses"][method][1]).mean(axis=0)[1] for s in e["samples"]])
    return y(a)-y(b)


def main():
    data=development()
    freeze(HERE/"weights.json",dict(train_ids=[d[0]["origin"] for d in data],weights=train(data)))
    folds=[]
    for j in range(0,len(data),2):
        left=data[:j]+data[j+2:]
        w=train(left)
        a,b=[predict(v[0],w) for v in data[j:j+2]]
        actual=1000*(data[j][1][1,1]-data[j+1][1][1,1])
        folds.append(dict(ids=[a["origin"],b["origin"]],actual=actual,
                          estimates={n:mirror_gap(a,b,n) for n in ("both","symmetric","side")},
                          choices={n:[a["choices"][n],b["choices"][n]] for n in ("symmetric","side","direct_binary","direct_margin")}))
    freeze(HERE/"development-folds.json",folds)
    print({n:round(np.mean([abs(f["estimates"][n]-f["actual"]) for f in folds]),2) for n in ("both","symmetric","side")})


if __name__=="__main__":
    main()
