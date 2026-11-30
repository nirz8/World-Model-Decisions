"""Verify initial evidence, action isolation and native cabinet outcomes for each pair."""
import argparse
import json
import numpy as np
from PIL import Image
from chooser import CAMERAS
from evaluate import HERE,dump,read
from late_evaluate import BANK,OPTIONS

def audit(phase):
    rows=[]
    for case in read(HERE/(phase+".json")):
        s=case["seed"];base=BANK/str(s)
        before=base/("continue" if phase=="late-development" else "prepare")
        meta=read(before/"before.json");sign=1 if case["fixture"]=="right" else -1
        pair=[];initial=None;mae=0.
        for route in OPTIONS:
            branch=base/route;r=read(branch/"result.json")
            assert r["seed"]==s and r["route"]==route and r["sha"]==meta["sha"]==read(branch/"before.json")["sha"]
            with np.load(branch/"inputs.npz") as z,np.load(before/"inputs.npz") as ref:
                for key in ref.files:
                    np.testing.assert_array_equal(z[key],ref[key])
                diff=z["steer"]-z["continue"]
                assert diff.shape==(82,7) and np.all(diff[32:]==0) and np.all(np.delete(diff,5,axis=1)==0)
                np.testing.assert_allclose(diff[:32,5],-sign*np.deg2rad(30)/(32*.14),atol=1e-12)
            for cam in CAMERAS:
                a=np.asarray(Image.open(before/"decision"/(cam+".png")),float)
                b=np.asarray(Image.open(branch/"decision"/(cam+".png")),float)
                mae=max(mae,float(abs(a-b).mean()))
            trace=r["trace"]
            if initial is None:
                initial=trace[0]
            assert initial==trace[0] and [x["t"] for x in trace]==list(range(83))
            angle=sign*np.array([x["hinge"] for x in trace])/(np.pi/2)
            np.testing.assert_allclose(angle,[x["opening"] for x in trace],atol=1e-12,rtol=0)
            np.testing.assert_array_equal(angle>=.9,[x["success"] for x in trace])
            ok=np.flatnonzero(angle>=.9)
            first=0 if r["inherited"] else int(ok[0]) if len(ok) else None
            assert first==r["first_success"] and abs(angle.max()-r["peak"])<1e-12
            pair.append(dict(first=first,peak=r["peak"],opening32=float(angle[32])))
        assert mae<.01
        rows.append(dict(seed=s,fixture=case["fixture"],sha=meta["sha"],opening_at_choice=initial["opening"],
                         worst_camera_mae=mae,**dict(zip(OPTIONS,pair))))
    y=np.array([[r[p]["first"] is not None for p in OPTIONS] for r in rows])
    report=dict(n=len(y),only_continue=int(sum(y[:,0]&~y[:,1])),only_steer=int(sum(y[:,1]&~y[:,0])),
                both=int(sum(y.all(1))),neither=int(sum(~y.any(1))),records=rows)
    dump(HERE/(phase+"-audit.json"),report)
    print(json.dumps({k:v for k,v in report.items() if k!="records"}))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("phase");audit(p.parse_args().phase)
