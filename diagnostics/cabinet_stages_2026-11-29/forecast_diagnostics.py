"""Compare generated plan differences with actual images and a pre-action physical baseline."""
import json
import sys

import numpy as np
from chooser import ROUTES, read, targets
from evaluate import BANK,HERE,VISION,dump


def analyze(phase):
    rows=read(HERE/(phase+"-forecast-choices.json"))
    development=read(HERE/"development-audit.json")["records"]
    record=[]
    for sid,row in rows.items():
        s=int(sid)
        f=read((BANK/sid)/("prepare" if (BANK/sid/"prepare").is_dir() else "keep")/"before.json")["fixture"]
        _,physical=targets(BANK,s,166)
        true_delta=float(physical[0,0]-physical[1,0])
        empirical=float(np.mean([r["keep"]["opening32"]-r["reseat"]["opening32"] for r in development if r["fixture"]==f]))
        actual=np.stack([np.load(VISION/("encode-"+phase+"-recorded")/f"{sid}-{p}.npz")["decoded"] for p in ROUTES]).astype(float)
        actual_rgb_delta=(actual[0]-actual[1])/255
        out=dict(seed=s,fixture=f,true_delta=true_delta,training_fixture_delta=empirical,
                 actual_rgb_difference=float(abs(actual_rgb_delta).mean()))
        for k in (1,5):
            stats=[]
            seed_images=[]
            for idx,seed in enumerate((305,306,307)):
                directory=VISION/("predict-"+phase+"-current")
                imgs=np.stack([np.load(directory/f"{sid}-{p}-d{k}-s{seed}.npz")["decoded"] for p in ROUTES]).astype(float)
                seed_images.append(imgs)
                delta=(imgs[0]-imgs[1])/255
                stats.append(dict(seed=seed,delta=float(np.subtract(*np.asarray(row[str(k)]["opening_and_grip"])[idx,:,0])),
                                  rgb_gap=float(abs(delta).mean()),gap_image_error=float(abs(delta-actual_rgb_delta).mean()),
                                  own_mae=float(abs(imgs-actual).mean()/255),swapped_mae=float(abs(imgs[::-1]-actual).mean()/255)))
            out[str(k)]=stats
            out["noise_gap_"+str(k)]=float(np.mean([np.abs(seed_images[a]-seed_images[b]).mean()/255
                                                     for a,b in ((0,1),(1,2),(0,2))]))
        record.append(out)
    true=np.array([r["true_delta"] for r in record])
    result=dict(n=len(rows),zero_motion_gap_mae=float(abs(true).mean()),
                development_fixture_gap_mae=float(np.mean([abs(r["true_delta"]-r["training_fixture_delta"]) for r in record])),
                mean_actual_pixel_separation=float(np.mean([r["actual_rgb_difference"] for r in record])))
    for k in ("1","5"):
        mean=np.array([np.mean([x["delta"] for x in r[k]]) for r in record])
        one={key:float(np.mean([x[key] for r in record for x in r[k]])) for key in
             ("rgb_gap","gap_image_error","own_mae","swapped_mae")}
        one.update(physical_gap_mae=float(abs(mean-true).mean()),
                   within_plan_across_seed_rgb_gap=float(np.mean([r["noise_gap_"+k] for r in record])),
                   correct_gap_sign=[int(np.sum((mean*true>0)&(abs(true)>=.02))),int(np.sum(abs(true)>=.02))])
        result[k]=one
    result["records"]=record
    dump(HERE/(phase+"-forecast-diagnostics.json"),result)
    print(json.dumps({k:v for k,v in result.items() if k!="records"}))


if __name__=="__main__":
    analyze(sys.argv[1])
