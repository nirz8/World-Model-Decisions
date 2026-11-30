"""Fit on development, seal independent choices, and grade paired physical outcomes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from chooser import (ROUTES, corrected, correction_features, direct_scores, fit_correction, image_features,
                     loo_direct, measured_images, present, read, targets)


HERE=Path(__file__).resolve().parent
OUTPUTS=HERE.parents[1]/"outputs"
BANK=OUTPUTS/"cabinet_bank_2026-11-29/results"
VISION=OUTPUTS/"cabinet_vision_2026-11-29/results"
FIT=HERE/"development-fit.npz"


def dump(path,value):
    text=json.dumps(value,indent=2,allow_nan=False)+"\n"
    if path.exists():
        assert path.read_text()==text, f"Frozen result differs at {path}"
    else:
        path.write_text(text)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect(phase):
    seeds=[c["seed"] for c in read(HERE/(phase+".json"))]
    enc=VISION/("encode-"+phase+"-current")
    items=[present(BANK,enc,s) for s in seeds]
    return seeds,items


def paired_images(source,ids,samples,kind):
    values=[]
    for seed,sample in zip(ids,samples):
        current=sample["copied"]
        pair=[]
        for route in ROUTES:
            if kind=="copied":
                future=current
            else:
                with np.load(source/f"{seed}-{route}.npz") as cache:
                    future=cache["decoded"]
            assert future.shape==(3,224,224,3) and future.dtype==np.uint8
            pair.append(image_features(future,current))
        values.append(pair)
    return np.array(values)


def read_phys(images,labels,test):
    n,_,cams,features=test.shape
    return measured_images(images.reshape(-1,cams,features),labels.reshape(-1,2),
                           test.reshape(-1,cams,features)).reshape(n,2,2)


def fit():
    seeds,items=collect("development")
    outputs=[targets(BANK,s,166) for s in seeds]
    y=np.stack([v[0] for v in outputs])
    truth=np.stack([v[1] for v in outputs])
    best,candidates=loo_direct(items,y)
    oo=candidates[best][2]
    fixture=np.array([s["fixture"] for s in items])
    fitted={k:np.stack([s[k] for s in items]) for k in ("geom","commands","latent","fixture")}
    fitted.update(direct_labels=y,truth=truth,best=np.array(best),seeds=np.array(seeds))
    metrics={}
    for kind in ("recorded","copied"):
        images=paired_images(VISION/"encode-development-recorded",seeds,items,kind)
        physical=[]
        for i in range(len(items)):
            keep=np.arange(len(items))!=i
            physical.append(read_phys(images[keep],truth[keep],images[i:i+1])[0])
        physical=np.array(physical)
        xx=correction_features(oo,physical,fixture)
        fitted["w_"+kind]=fit_correction(xx,y,oo)
        fitted["images_"+kind]=images.astype(np.float32)
        metrics[kind]=dict(opening_mae=float(abs(physical[:,:,0]-truth[:,:,0]).mean()),
                           bilateral_accuracy=float(((physical[:,:,1]>=.5)==truth[:,:,1]).mean()))
    if FIT.exists():
        with np.load(FIT) as z:
            for k in fitted:
                np.testing.assert_array_equal(z[k],fitted[k])
    else:
        np.savez_compressed(FIT,**fitted)
    result=dict(seeds=seeds,fit_sha=sha(FIT),selected=best,
                source_sha={p.name:sha(p) for p in [HERE/"chooser.py",HERE/"evaluate.py",HERE/"development.json"]},
                attainable=int(y.max(1).sum()),direct={m:dict(completions=n,brier=e) for m,(n,e,_) in candidates.items()},
                image_readout_heldout=metrics)
    dump(HERE/"development-fit.json",result)
    print(json.dumps(result))


def direct_from_fit(fit,items):
    train=[{k:fit[k][i] for k in ("geom","commands","latent","fixture")} for i in range(len(fit["seeds"]))]
    return direct_scores(train,fit["direct_labels"],items,str(fit["best"]))


def seal(phase):
    ids,items=collect(phase)
    with np.load(FIT) as f:
        scores=direct_from_fit(f,items)
        fixture=[s["fixture"] for s in items]
        copied=paired_images(None,ids,items,"copied")
        prop=read_phys(f["images_copied"],f["truth"],copied)
        ctrl=corrected(scores,prop,fixture,f["w_copied"])
    receipt={str(i):dict(sha=v["sha"],fit_sha=sha(FIT),direct_scores=q.tolist(),direct=ROUTES[int(q.argmax())],
                         current_margin=float(c),current_only=ROUTES[int(c<0)]) for i,v,q,c in zip(ids,items,scores,ctrl)}
    dump(HERE/(phase+"-choices.json"),receipt)
    print("Sealed",len(receipt),phase,"direct choices")


def grade(phase):
    ids,items=collect(phase)
    receipt=read(HERE/(phase+"-choices.json"))
    scores=np.array([receipt[str(i)]["direct_scores"] for i in ids])
    direct=scores.argmax(1)
    labels,truth=zip(*(targets(BANK,s,166) for s in ids))
    labels=np.stack(labels).astype(int);truth=np.stack(truth)
    images=paired_images(VISION/("encode-"+phase+"-recorded"),ids,items,"recorded")
    with np.load(FIT) as f:
        prop=read_phys(f["images_recorded"],f["truth"],images)
        margin=corrected(scores,prop,[s["fixture"] for s in items],f["w_recorded"])
        exchanged=corrected(scores,prop[:,::-1],[s["fixture"] for s in items],f["w_recorded"])
    idx=np.arange(len(ids));chosen=(margin<0).astype(int)
    d=labels[idx,direct];a=labels[idx,chosen];attainable=labels.max(1)
    rescue=(a>d);broken=(a<d);miss=d<attainable
    fixed=labels.sum(0);unique=labels.sum(1)==1
    kinds=[s["fixture"] for s in items]
    outcomes={ROUTES[j]+"_only":int((unique & (labels[:,j]==1)).sum()) for j in (0,1)}
    outcomes.update(both=int((labels.sum(1)==2).sum()),neither=int((labels.sum(1)==0).sum()))
    true_delta=truth[:,0,0]-truth[:,1,0]
    measured_delta=prop[:,0,0]-prop[:,1,0]
    discriminable=np.abs(true_delta)>=.02
    records=[]
    for j,s in enumerate(ids):
        records.append(dict(seed=s,fixture="right" if kinds[j] else "left",native=labels[j].tolist(),
                            direct=ROUTES[direct[j]],actual32=ROUTES[chosen[j]],
                            exchanged32=ROUTES[int(exchanged[j]<0)],fixed=bool(rescue[j]),
                            broken=bool(broken[j]),measured=prop[j].tolist(),truth=truth[j].tolist(),
                            margin=float(margin[j])))
    gate=dict(four_direct_misses=int(miss.sum())>=4,
              two_configurations=len(set(np.asarray(kinds)[miss]))>=2,
              three_sole_winners_each=min(outcomes["keep_only"],outcomes["reseat_only"])>=3,
              four_over_fixed=int(attainable.sum()-max(fixed))>=4,three_image_net=int(a.sum()-d.sum())>=3)
    report=dict(phase=phase,n=len(ids),outcomes=outcomes,attainable=int(attainable.sum()),
                always_keep=int(fixed[0]),always_reseat=int(fixed[1]),direct=int(d.sum()),actual32=int(a.sum()),
                avoidable_misses=int(miss.sum()),fixes=int(rescue.sum()),breaks=int(broken.sum()),conditions=gate,
                current_control=int(sum(labels[j,ROUTES.index(receipt[str(s)]["current_only"])] for j,s in enumerate(ids))),
                exchanged32=int(labels[idx,(exchanged<0).astype(int)].sum()),
                opening_mae=float(abs(prop[:,:,0]-truth[:,:,0]).mean()),
                opening_gap_mae=float(abs(measured_delta-true_delta).mean()),
                gap_sign_agreement=[int(np.count_nonzero(discriminable & (true_delta*measured_delta>0))),int(discriminable.sum())],
                records=records)
    dump(HERE/(phase+"-results.json"),report)
    print(json.dumps({k:v for k,v in report.items() if k!="records"}))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("fit","seal","grade"))
    parser.add_argument("phase",nargs="?",default="qualification")
    args=parser.parse_args()
    if args.action=="fit":
        fit()
    elif args.action=="seal":
        seal(args.phase)
    else:
        grade(args.phase)
