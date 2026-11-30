"""Fit and independently evaluate the late continue-versus-steer decision."""
import argparse
import json
from pathlib import Path

import numpy as np
from chooser import direct_scores, image_features, measured_images
from evaluate import HERE,OUTPUTS,VISION,dump,read,sha
from late_perception import bar_offset


BANK=OUTPUTS/"cabinet_latebank_2026-11-29/results"
OPTIONS=("continue","steer")
FIT=HERE/"late-fit.npz"
METHODS=("keep","reseat","prior","fixture","stump","geometry-0.4","geometry-1.5","commands-0.4",
         "commands-1.5","visual-0.4","visual-1.5","peak:geometry-0.4","peak:visual-1.5")


def current(phase):
    seeds=[v["seed"] for v in read(HERE/(phase+".json"))]
    samples=[]
    for s in seeds:
        base=BANK/str(s)
        d=base/("prepare" if (base/"prepare/before.json").exists() else "continue")
        start,grip=read(d/"before.json"),read(d/"grip-info.json")
        right=start["fixture"]=="right";pad=np.asarray(start["pad"])
        along=np.asarray(grip["along"]);normal=np.asarray(grip["normal"]);center=np.asarray(grip["center"])
        local=np.stack([normal,along,[0.,0.,1.]])
        corrected=local@(pad-center)
        delta,visible=bar_offset(d/"decision",pad,right)
        delta3=local@np.r_[delta,0.]
        with np.load(d/"inputs.npz") as z:
            history=z["history"]
            h=history[[-32,-24,-16,-8,-1]]
            arm=(h[:,:3]-h[-1,:3])@local.T
            relative=(h[-1,:3]-pad)@local.T
            raw=np.r_[z["continue"].ravel(),z["steer"].ravel(),z["chosen_grip_plan"][52:84].ravel()]
        fixture=float(right)
        simple=np.r_[fixture, start["original_choice"]=="keep",corrected/.1,delta3[:2]/.01,visible,
                     np.linalg.norm(delta)/.01,abs(h[-1,7:]).sum()/.02,relative/.05,h[-1,3:7],
                     (local@np.array(grip["correction_m"]))/.02]
        geom=np.r_[simple,(arm/.04).ravel(),(h[:,7:9]/.02).ravel(),h[:,3:7].ravel(),h[-1,:3]]
        with np.load(VISION/("encode-"+phase+"-current")/f"{s}.npz") as z:
            latent=z["feature"].ravel();copied=z["decoded"]
        samples.append(dict(geom=geom,commands=raw,fixture=fixture,latent=latent,copied=copied,
                            simple=simple,sha=start["sha"],bar_visible=visible))
    return seeds,samples


def truth(seed):
    labels=[];phys=[];peaks=[]
    for option in OPTIONS:
        r=read(BANK/str(seed)/option/"result.json");t=r["trace"];x=t[32]
        assert r["first_success"]== (0 if r["inherited"] else next((v["t"] for v in t if v["success"]),None))
        labels.append(float(r["first_success"] is not None))
        peaks.append(np.clip((r["peak"]-.65)/.45,0,1))
        phys.append([x["opening"],float(all(any(f"finger{j}_" in n for n in x["contacts"]) for j in (1,2))),float(x["fridge"])])
    return np.array(labels),np.array(phys),np.array(peaks)


def direct(train,y,peaks,query,method):
    if method.startswith("peak:"):
        return direct_scores(train,peaks,query,method.split(":")[1])
    if method!="stump":
        return direct_scores(train,y,query,method)
    x=np.stack([s["simple"] for s in train]);idx=np.arange(len(y))
    best=(-1,-np.inf);split=None
    for k in range(x.shape[1]):
        for threshold in np.unique(np.quantile(x[:,k],[.2,.35,.5,.65,.8])):
            group=x[:,k]<=threshold
            if min(group.sum(),(~group).sum())<3:
                continue
            rates=np.stack([(y[~group].sum(0)+1)/((~group).sum()+2),(y[group].sum(0)+1)/(group.sum()+2)])
            pred=rates[group.astype(int)]
            criterion=(int(y[idx,pred.argmax(1)].sum()),-float(np.mean((y-pred)**2)))
            if criterion>best:
                best=criterion;split=(k,threshold,rates)
    if split is None:
        return np.tile(y.mean(0),(len(query),1))
    k,threshold,rates=split
    return rates[np.array([s["simple"][k]<=threshold for s in query]).astype(int)]


def select(samples,y,peaks):
    vals={}
    for method in METHODS:
        pred=[]
        for i in range(len(y)):
            mask=np.arange(len(y))!=i
            pred.extend(direct([s for j,s in enumerate(samples) if mask[j]],y[mask],peaks[mask],[samples[i]],method))
        pred=np.asarray(pred)
        vals[method]=(int(y[np.arange(len(y)),pred.argmax(1)].sum()),float(np.mean((y-pred)**2)),pred)
    best=min(METHODS,key=lambda k:(-vals[k][0],vals[k][1],METHODS.index(k)))
    return best,vals


def image_pairs(phase,seeds,items,copied):
    data=[]
    for s,q in zip(seeds,items):
        pair=[]
        for p in OPTIONS:
            if copied:
                image=q["copied"]
            else:
                with np.load(VISION/("encode-"+phase+"-recorded")/f"{s}-{p}.npz") as z:
                    image=z["decoded"]
            pair.append(image_features(image,q["copied"]))
        data.append(pair)
    return np.array(data)


def sensor(train,y,test):
    c,f=test.shape[-2:]
    return measured_images(train.reshape(-1,c,f),y.reshape(-1,3),test.reshape(-1,c,f)).reshape(-1,2,3)


def design(scores,properties,fixture):
    x=[]
    for d,q,r in zip(scores,properties,fixture):
        opening=(q[:,0]-.85)/.15
        grip=q[:,1];fridge=q[:,2]
        x.append(np.r_[1.,d[0]-d[1],opening,grip,fridge,opening*grip,
                       (opening[0]-opening[1])*r,(fridge[0]-fridge[1])*r])
    return np.stack(x)


def score(head,d,prop,fixture):
    return d[:,0]-d[:,1]+design(d,prop,fixture)@head


def fit():
    seeds,items=current("late-development")
    y,phy,pk=map(np.stack,zip(*(truth(s) for s in seeds)))
    best,methods=select(items,y,pk);d=methods[best][2]
    state={k:np.stack([s[k] for s in items]) for k in ("geom","commands","latent","fixture","simple")}
    state.update(best=np.array(best),labels=y,physical=phy,peaks=pk)
    metrics={}
    for kind in ("copied","recorded"):
        im=image_pairs("late-development",seeds,items,kind=="copied").astype(np.float32)
        oof=[]
        for j in range(len(y)):
            m=np.arange(len(y))!=j
            oof.append(sensor(im[m],phy[m],im[j:j+1])[0])
        p=np.array(oof);xx=design(d,p,state["fixture"])
        residual=y[:,0]-y[:,1]-(d[:,0]-d[:,1])
        state["w_"+kind]=np.linalg.solve(xx.T@xx+3*np.eye(xx.shape[1]),xx.T@residual)
        state["images_"+kind]=im
        metrics[kind]=dict(opening_mae=float(abs(phy[:,:,0]-p[:,:,0]).mean()),
                          grip_accuracy=float((phy[:,:,1]==(p[:,:,1]>=.5)).mean()),
                          fridge_accuracy=float((phy[:,:,2]==(p[:,:,2]>=.5)).mean()))
    if FIT.is_file():
        with np.load(FIT) as z:
            for key in state:
                np.testing.assert_array_equal(z[key],state[key])
    else:
        np.savez_compressed(FIT,**state)
    # keep and reseat are the names of the reused fixed-index baselines in direct_scores.
    readable_names={"keep":"always_continue","reseat":"always_steer"}
    result=dict(selected=readable_names.get(best,best),fit_sha=sha(FIT),attainable=int(y.max(1).sum()),
                methods={readable_names.get(k,k):dict(completions=n,brier=e) for k,(n,e,_) in methods.items()},
                image_readout=metrics,visible_handle=sum(s["bar_visible"] for s in items))
    dump(HERE/"late-development-fit.json",result)
    print(json.dumps(result))


def direct_fit(f,items):
    train=[{k:f[k][i] for k in ("geom","commands","latent","fixture","simple")} for i in range(len(f["labels"]))]
    return direct(train,f["labels"],f["peaks"],items,str(f["best"]))


def seal(phase):
    ids,items=current(phase)
    with np.load(FIT) as f:
        d=direct_fit(f,items)
        prop=sensor(f["images_copied"],f["physical"],image_pairs(phase,ids,items,True))
        m=score(f["w_copied"],d,prop,[s["fixture"] for s in items])
    out={str(i):dict(sha=s["sha"],fit_sha=sha(FIT),direct=OPTIONS[int(q.argmax())],direct_scores=q.tolist(),
                     current=OPTIONS[int(t<0)],current_margin=float(t)) for i,s,q,t in zip(ids,items,d,m)}
    dump(HERE/(phase+"-choices.json"),out)
    print("Sealed",len(out),phase)


def grade(phase):
    ids,items=current(phase);receipt=read(HERE/(phase+"-choices.json"))
    d=np.stack([receipt[str(i)]["direct_scores"] for i in ids])
    fixture=np.array([s["fixture"] for s in items])
    y,truth_phys,_=map(np.stack,zip(*(truth(s) for s in ids)))
    with np.load(FIT) as f:
        prop=sensor(f["images_recorded"],f["physical"],image_pairs(phase,ids,items,False))
        m=score(f["w_recorded"],d,prop,fixture);swap=score(f["w_recorded"],d,prop[:,::-1],fixture)
    idx=np.arange(len(y));dv=y[idx,d.argmax(1)];av=y[idx,(m<0).astype(int)]
    attainable=y.max(1);wins=(y.sum(1)==1)[:,None]*y
    counts=wins.sum(0);miss=dv<attainable
    actual_gap=truth_phys[:,0,0]-truth_phys[:,1,0];estimated=prop[:,0,0]-prop[:,1,0];mask=abs(actual_gap)>=.02
    gates=dict(four_direct_misses=int(miss.sum())>=4,two_configurations=len(set(fixture[miss]))>=2,
               three_each=bool(counts.min()>=3),four_over_fixed=bool(attainable.sum()-max(y.sum(0))>=4),
               three_net=bool((av-dv).sum()>=3))
    rows=[dict(seed=s,fixture="right" if fixture[j] else "left",outcomes=y[j].astype(int).tolist(),direct=OPTIONS[d[j].argmax()],
               recorded=OPTIONS[int(m[j]<0)],measured=prop[j].tolist(),truth=truth_phys[j].tolist()) for j,s in enumerate(ids)]
    result=dict(n=len(y),sole=dict(zip(OPTIONS,map(int,counts))),both=int((y.sum(1)==2).sum()),neither=int((y.sum(1)==0).sum()),
                fixed=dict(zip(OPTIONS,map(int,y.sum(0)))),attainable=int(attainable.sum()),
                direct=int(dv.sum()),actual32=int(av.sum()),fixes=int((av>dv).sum()),breaks=int((av<dv).sum()),
                current_control=int(sum(y[j,OPTIONS.index(receipt[str(s)]["current"])] for j,s in enumerate(ids))),
                exchanged=int(y[idx,(swap<0).astype(int)].sum()),opening_mae=float(abs(prop[:,:,0]-truth_phys[:,:,0]).mean()),
                gap_sign_agreement=[int(np.count_nonzero(mask & (actual_gap*estimated>0))),int(mask.sum())],criteria=gates,rows=rows)
    dump(HERE/(phase+"-results.json"),result)
    print(json.dumps({k:v for k,v in result.items() if k!="rows"}))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=("fit","seal","grade"))
    p.add_argument("phase",nargs="?",default="late-qualification");a=p.parse_args()
    if a.action=="fit":
        fit()
    else:
        (seal if a.action=="seal" else grade)(a.phase)
