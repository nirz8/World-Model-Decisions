"""Retrospective counterfactual evidence and horizon checks, with development-only fitting."""
import json
from pathlib import Path

import numpy as np
from chooser import ROUTES,corrected,correction_features,fit_correction,loo_direct,read,targets
from evaluate import BANK,FIT,HERE,collect,dump


def measurements(ids,t):
    result=[]
    for s in ids:
        rows=[]
        for p in ROUTES:
            v=read(BANK/str(s)/p/"result.json")["trace"][t]
            held=all(any(f"finger{j}_" in name for name in v["contacts"]) for j in (1,2))
            rows.append([v["opening"],float(held)])
        result.append(rows)
    return np.array(result)


def tally(margin,y,direct):
    idx=np.arange(len(y))
    a=y[idx,(margin<0).astype(int)]
    b=y[idx,direct.argmax(1)]
    return dict(completions=int(a.sum()),fixed=int((a>b).sum()),broken=int((a<b).sum()),
                choices=[ROUTES[int(v<0)] for v in margin])


def run(phase):
    dev,train=collect("development")
    ids,test=collect(phase)
    y=np.stack([targets(BANK,s,166)[0] for s in dev])
    v=np.stack([targets(BANK,s,166)[0] for s in ids])
    best,methods=loo_direct(train,y)
    oof=methods[best][2]
    choice=read(HERE/(phase+"-choices.json"))
    pred=np.array([choice[str(s)]["direct_scores"] for s in ids])
    train_fixture=np.array([x["fixture"] for x in train]);test_fixture=np.array([x["fixture"] for x in test])
    rows={}
    with np.load(FIT) as fit:
        assert best==str(fit["best"])
        ref=corrected(pred,measurements(ids,32),test_fixture,fit["w_recorded"])
        rows["actual32_into_frozen_image_head"]=tally(ref,v,pred)
    for t in (16,26,32,48,64,96,128):
        a,b=measurements(dev,t),measurements(ids,t)
        xx=correction_features(oof,a,train_fixture)
        w=fit_correction(xx,y,oof)
        margin=corrected(pred,b,test_fixture,w)
        rows[str(t)]=tally(margin,v,pred)
    dump(HERE/(phase+"-physical-diagnostic.json"),dict(phase=phase,seeds=ids,rows=rows))
    print(json.dumps({k:{a:b for a,b in z.items() if a!="choices"} for k,z in rows.items()}))


if __name__=="__main__":
    import sys
    run(sys.argv[1])
