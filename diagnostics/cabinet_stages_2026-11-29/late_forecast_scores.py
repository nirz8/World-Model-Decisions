"""Seal wrist choices using only pre-action inputs, then evaluate physical transfer."""
import argparse
import json
import numpy as np
from chooser import distance,image_features
from evaluate import HERE,VISION,dump,read,sha
from forecast_scores import interval,paired
from late_evaluate import BANK,FIT,OPTIONS,current,direct_fit,score,sensor,truth

SEEDS=(305,306,307)
SPLITS=("late-development","late-qualification","late-confirmation")

def decode(phase):
    ids,items=current(phase)
    folder=VISION/("predict-"+phase+"-current")
    with np.load(FIT) as f:
        train=f["images_recorded"];targets=f["physical"]
    result={}
    for s,item in zip(ids,items):
        d=BANK/str(s)/("continue" if phase=="late-development" else "prepare")
        props={};bad=False
        with np.load(d/"inputs.npz") as actions:
            for steps in (1,5):
                feats=[]
                for seed in SEEDS:
                    pair=[]
                    for name in OPTIONS:
                        with np.load(folder/f"{s}-{name}-d{steps}-s{seed}.npz") as z:
                            assert int(z["steps"])==steps and int(z["seed"])==seed and str(z["option"])==name and float(z["error"])<=1e-6
                            np.testing.assert_array_equal(z["commands"],actions[name][:32])
                            rgb=z["decoded"]
                            valid=rgb.shape==(3,224,224,3) and rgb.dtype==np.uint8 and all(v.std()>=6. for v in rgb)
                            bad |= not valid
                            pair.append(image_features(rgb if valid else item["copied"],item["copied"]))
                    feats.append(pair)
                props[str(steps)]=sensor(train,targets,np.array(feats)).tolist()
        result[str(s)]=dict(physical=props,missing=bool(bad),sha=item["sha"])
    dump(HERE/(phase+"-forecast-readout.json"),result)
    print("Decoded",phase,len(ids),flush=True)

def regression(train,items,values):
    a=np.zeros((len(train),len(train)));b=np.zeros((len(items),len(train)))
    for key in ("geom","commands","latent"):
        k,q=distance(np.stack([s[key] for s in train]),np.stack([s[key] for s in items]))
        a+=k/3;b+=q/3
    mean=values.mean(0)
    weights=np.linalg.solve(np.exp(-a)+.5*np.eye(len(train)),(values-mean).reshape(len(train),-1))
    return mean+(np.exp(-b)@weights).reshape(len(items),2,3)

def seal(phase):
    trids,train=current("late-development");ids,items=current(phase)
    trprop=read(HERE/"late-development-forecast-readout.json")
    pred=read(HERE/(phase+"-forecast-readout.json"));direct=read(HERE/(phase+"-choices.json"))
    residual_base=np.stack([np.mean(trprop[str(s)]["physical"]["5"],axis=0) for s in trids])
    with np.load(FIT) as f:
        y=f["physical"];ds=direct_fit(f,items);weights=f["w_recorded"]
    residual=regression(train,items,y-residual_base)
    plain=regression(train,items,y)
    rows={}
    for j,(sid,item,d) in enumerate(zip(ids,items,ds)):
        key=str(sid);p=pred[key];q=direct[key]
        assert p["sha"]==q["sha"]==item["sha"]
        np.testing.assert_allclose(d,q["direct_scores"],rtol=0,atol=1e-12)
        row=dict(sha=q["sha"],direct=q["direct"],current=q["current"],missing=p["missing"],fit_sha=q["fit_sha"])
        raw=np.array(p["physical"]["5"]);one=np.array(p["physical"]["1"])
        corrected=raw.mean(0)+residual[j]
        for name,properties in (("one",one),("five",raw),("exchanged",raw[:,::-1]),
                                ("corrected",corrected[None]),("corrected_exchanged",(raw.mean(0)[::-1]+residual[j])[None]),
                                ("no_generated",plain[j:j+1])):
            margins=score(weights,np.tile(d,(len(properties),1)),properties,[item["fixture"]]*len(properties))
            chosen=OPTIONS[int(margins.mean()<0)]
            gap=float(np.mean(properties[:,0,0]-properties[:,1,0]))
            only_open=q["direct"] if gap==0 or (p["missing"] and name!="no_generated") else OPTIONS[int(gap<0)]
            row[name]=dict(progress_choice=only_open,choice=q["direct"] if p["missing"] and name!="no_generated" else chosen,
                           margin=float(margins.mean()),properties=properties.mean(0).tolist())
        # Present the candidates in a deterministic, outcome-independent shuffled order.
        # Recover their fixed physical roles from signed yaw rather than the display slot.
        order=np.random.default_rng(50000+sid).permutation(2)
        with np.load(BANK/key/"prepare"/"inputs.npz") as plans:
            pairs=[plans[OPTIONS[n]][:32] for n in order]
        sign=1 if item["fixture"] else -1
        straight=int(np.argmax([sign*p[:,5].sum() for p in pairs]))
        actual_roles=[OPTIONS[0] if j==straight else OPTIONS[1] for j in range(2)]
        assert actual_roles==[OPTIONS[j] for j in order]
        row["presentation"]=actual_roles
        rows[key]=row
    dump(HERE/(phase+"-forecast-choices.json"),rows)
    print("Sealed before execution",phase,len(rows),flush=True)

def grade(phase):
    rows=read(HERE/(phase+"-forecast-choices.json"));keys=list(rows)
    y,actual,_=map(np.stack,zip(*(truth(int(k)) for k in keys)))
    methods=["one","five","corrected","no_generated","exchanged","corrected_exchanged"]
    choice=lambda name:np.array([OPTIONS.index(rows[k][name] if name in ("direct","current") else rows[k][name]["choice"]) for k in keys])
    choices={m:choice(m) for m in ["direct","current",*methods]};idx=np.arange(len(y))
    utility={m:y[idx,v] for m,v in choices.items()}
    delta=actual[:,0,0]-actual[:,1,0];clear=abs(delta)>=.02
    errors={};stats={}
    for name in methods:
        props=np.array([rows[k][name]["properties"] for k in keys])
        gap=props[:,0,0]-props[:,1,0];err=abs(gap-delta);errors[name]=err
        stats[name]=dict(mean_gap_error_points=float(err.mean()*100),mean_absolute_predicted_gap_points=float(abs(gap).mean()*100),
            correct_gap_direction=int(np.count_nonzero(clear&(gap*delta>0))),opening_mae_points=float(abs(props[:,:,0]-actual[:,:,0]).mean()*100),
            grip_correct=int(np.count_nonzero((props[:,:,1]>=.5)==actual[:,:,1])),fridge_correct=int(np.count_nonzero((props[:,:,2]>=.5)==actual[:,:,2])))
    comparisons={}
    for a,b in (("five","one"),("five","direct"),("five","current"),("five","exchanged"),("corrected","five"),
                ("corrected","direct"),("corrected","no_generated"),("corrected","corrected_exchanged")):
        contrasts=paired(utility[a],utility[b]);contrasts["changed_choices"]=int((choices[a]!=choices[b]).sum())
        if b in errors:
            diff=(errors[b]-errors[a])*100
            contrasts.update(gap_error_reduction_points=float(diff.mean()),gap_error_reduction_95=interval(diff),
                             starts_with_less_gap_error=int((diff>0).sum()))
        comparisons[a+"_vs_"+b]=contrasts
    report=dict(n=len(y),attainable=int(y.max(1).sum()),sole_winner=int((y.sum(1)==1).sum()),
              unreadable=sum(rows[k]["missing"] for k in keys),clear_gap_starts=int(clear.sum()),
              actual_mean_absolute_gap_points=float(abs(delta).mean()*100),physical=stats,comparisons=comparisons,
              completions={m:int(v.sum()) for m,v in utility.items()},
              per_origin=[dict(seed=int(k),outcomes=y[j].astype(int).tolist(),true_properties=actual[j].tolist()) for j,k in enumerate(keys)])
    dump(HERE/(phase+"-forecast-results.json"),report)
    print(json.dumps({k:v for k,v in report.items() if k!="per_origin"}))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("decode","seal","grade"));p.add_argument("phase",choices=SPLITS)
    args=p.parse_args()
    {"decode":decode,"seal":seal,"grade":grade}[args.action](args.phase)
