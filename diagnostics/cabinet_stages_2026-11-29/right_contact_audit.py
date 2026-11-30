"""Verify common resets, estimate paired height effects and identify collision or grasp loss."""
from collections import Counter, defaultdict
import json
import numpy as np
from PIL import Image
from chooser import CAMERAS
from evaluate import HERE,OUTPUTS,dump,read
from late_evaluate import OPTIONS
BASE=OUTPUTS/"cabinet_grid_2026-11-29/results"

def finger(row):
    return all(any(f"finger{i}_" in c for c in row["contacts"]) for i in (1,2))

def audit():
    reset=None;cases=[];groups=defaultdict(list)
    for cell in read(HERE/"right-contact-grid.json"):
        folder=BASE/str(cell["seed"])/str(cell["reset_seed"])
        a=folder/"continue";stem=a/"grip/reset"
        obs=np.load(stem/"observed.npz")
        reset_features=[obs[k].copy() for k in sorted(obs.files)]
        rgb=[np.array(Image.open(stem/(k+".png")),float) for k in CAMERAS]
        if reset is None:
            reset=reset_features,rgb
        for v,w in zip(reset[0],reset_features):
            np.testing.assert_array_equal(v,w)
        pixel_error=max(float(abs(v-w).mean()) for v,w in zip(reset[1],rgb))
        assert pixel_error<.01
        pair={};initial=None;sha=read(a/"before.json")["sha"]
        for p in OPTIONS:
            d=folder/p
            before=read(d/"before.json");result=read(d/"result.json")
            assert before["sha"]==sha==result["sha"] and result["seed"]==cell["reset_seed"]
            with np.load(a/"inputs.npz") as ref,np.load(d/"inputs.npz") as zz:
                for k in ref.files:
                    np.testing.assert_array_equal(ref[k],zz[k])
                diff=zz["steer"]-zz["continue"]
                assert np.all(diff[32:]==0) and not np.any(np.delete(diff,5,axis=1))
            t=result["trace"];assert len(t)==83
            if initial is None:initial=t[0]
            assert t[0]==initial
            angle=np.array([x["hinge"] for x in t])/(np.pi/2)
            np.testing.assert_allclose(angle,[v["opening"] for v in t],atol=1e-12,rtol=0)
            ok=np.flatnonzero(angle>=.9)
            first=0 if result["inherited"] else (int(ok[0]) if len(ok) else None)
            assert first==result["first_success"]
            blocked=next((x["t"] for x in t if x["fridge"]),None)
            held=np.array([finger(x) for x in t])
            last=int(np.flatnonzero(held)[-1]) if held.any() else None
            pair[p]=dict(first_success=first,peak=float(angle.max()),opening32=float(angle[32]),fridge_first=blocked,
                         bilateral_at32=bool(held[32]),last_bilateral=last)
        winners=tuple(p for p in OPTIONS if pair[p]["first_success"] is not None)
        row=dict(cell=cell["seed"],lateral_mm=cell["side_mm"],depth_mm=cell["depth_mm"],height_mm=cell["height_mm"],
                 initial_grip_plan=before["original_choice"],opening_before=initial["opening"],reset_image_error=pixel_error,
                 winners=list(winners),**pair)
        groups[(cell["side_mm"],cell["depth_mm"])].append(row);cases.append(row)
    contrasts=[]
    for (side,depth),rs in groups.items():
        lo,hi=sorted(rs,key=lambda r:r["height_mm"])
        assert [lo["height_mm"],hi["height_mm"]]==[-22.,-9.]
        contrasts.append(dict(lateral_mm=side,depth_mm=depth,low_winners=lo["winners"],high_winners=hi["winners"],
                              same_grip_decision=lo["initial_grip_plan"]==hi["initial_grip_plan"],
                              opposite_sole_winners=len(lo["winners"])==len(hi["winners"])==1 and lo["winners"]!=hi["winners"],
                              height_changed_available_plans=lo["winners"]!=hi["winners"]))
    classes=dict(Counter("+".join(r["winners"]) or "neither" for r in cases))
    out=dict(independent_native_resets=1,controlled_initializations=len(cases),outcome_counts=classes,
             crossed_height_pairs=contrasts,records=cases)
    dump(HERE/"right-contact-results.json",out)
    print(json.dumps(dict(counts=classes,reversals=sum(c["opposite_sole_winners"] for c in contrasts))))
if __name__=="__main__":
    audit()
