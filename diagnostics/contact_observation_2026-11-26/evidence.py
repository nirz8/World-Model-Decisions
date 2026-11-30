"""Read only pre-choice inputs here. Outcome records are loaded by the grading code."""
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import ConvexHull

from package_run import HERE,ROOT,OUT,OLD,DEV,TEST,PLANS,sha

SHIFT=HERE.with_name("shifted_finish_2026-11-26")
sys.path.insert(0,str(SHIFT))
import study as original
from model import features, SEEDS, read, freeze, forecast, ridge
from forecast import CROP, FRONT, block, fit_box
from wide_route import read_front,as_pose

PRIOR=OLD.with_name("side_contact_push_2026-11-25")


def previous(i):
    return PRIOR if i in DEV else OLD


def probe_dir(i):
    return OUT/f"prepare{(1,4)[i%2]}/results"/f"{i}-{'tight' if i in DEV else 'probe'}-0"


def archive_rows():
    return {e["origin"]:e for bank in (PRIOR,OLD) for e in read(bank/"sealed-choices.json")["rows"]}


def geometry(marks,post,sign,remaining):
    m=np.asarray(marks)
    centre=m.mean(axis=0)
    direction=m[1]-m[0]
    direction/=np.linalg.norm(direction)
    normal=np.array([-direction[1],direction[0]])
    rect=np.array([centre+a*.030*direction+b*.018*normal for a in (-1,1) for b in (-1,1)])
    end=rect+[remaining,0]
    points=np.vstack([rect,end])
    hull=ConvexHull(points)
    vertices=points[hull.vertices]
    v=np.roll(vertices,-1,axis=0)-vertices
    to_post=np.asarray(post)-vertices
    t=np.clip((v*to_post).sum(axis=1)/(v*v).sum(axis=1),0,1)
    gap=np.linalg.norm(to_post-t[:,None]*v,axis=1).min()
    if np.all(hull.equations[:,:2]@post+hull.equations[:,2]<=0):
        gap=-gap
    return 1000*np.array([gap-.012,end[:,0].min()-.105,sign*centre[1]])


def views(d,t,cal,sg):
    with np.load(d/f"obs{t}.npz") as obs:
        projections=[obs["projection"],obs["projection_right"]]
        pose=as_pose(read_front(obs,dict(zip(FRONT,projections)),np.array(cal["origin"]),np.array(cal["frame"])))
    return block(pose[:2],sg) if all(v is not None for v in pose[:2]) else np.full(3,np.nan)


def read_case(i,e,design):
    d=probe_dir(i)
    cal=read(d/"calibration.json")
    sg=e["sign"]
    px={t:views(d,t,cal,sg) for t in (12,14,16)}
    v=px[16]-px[12]
    history=[1000*v[0],1000*v[1],np.rad2deg(np.arctan2(np.sin(v[2]),np.cos(v[2]))),1000*(px[16][1]-px[14][1])]
    with np.load(d/"obs0.npz") as obs:
        matrices=[CROP@obs[n][:3] for n in ("projection","projection_right")]
    camera=(matrices,np.array(cal["origin"]),np.array(cal["frame"]))
    x=features(e,True)
    old_drift=x@design["weights"]["drift"]
    old_direct=(x@design["weights"]["components"]).reshape(2,3)
    post=e["initial"][2]
    paths=[d/n for n in ("obs0.npz","obs12.npz","obs14.npz","obs16.npz","legal0.npz","legal16.npz",
                          "plan-tight.npy","plan-wide.npy","calibration.json")]
    ext=[]
    anchors={}
    observed={}
    for t0 in (0,16):
        k=i+10000*int(t0>0)
        samples=[]
        found=[]
        for j,s in enumerate(SEEDS):
            cells=[]
            valid=[]
            for idx,p in enumerate(PLANS):
                reuse=t0==0 and p=="wide"
                name=f"{k}-{p}-{s}.npz"
                path=(previous(i) if reuse else OUT)/f"predict{2+i%2}"/name
                (ext if reuse else paths).append(path)
                with np.load(path) as z:
                    np.testing.assert_array_equal(z["commands"],np.load(d/f"plan-{p}.npy")[t0:t0+32])
                    assert z["sample_seed"]==s and z["command_error"]<=1e-6
                    marks,_=fit_box([z["future_image"],z["future_image2"]],*camera)
                valid.append(marks is not None)
                if marks is None:
                    marks=e["samples"][0]["poses"]["command_fit"][idx]
                cells.append(geometry(marks,post,sg,.145*(1-t0/48)))
            samples.append(cells)
            found.append(valid)
        anchors[str(t0)]=np.array(samples)
        observed[str(t0)]=found
    exact=[]
    for sample in e["samples"]:
        pair=np.array([geometry(m,post,sg,.145) for m in sample["poses"]["side"]])
        pair[:,2]+=old_drift
        exact.append(pair)
    return dict(origin=i,x=x,history=np.array(history),anchors=anchors,readable=observed,
                old_forecast=np.array(exact),old_direct=old_direct[None,...],old=e,
                input_hashes={str(p.relative_to(OUT)):sha(p) for p in paths},
                external_hashes={str(p.relative_to(ROOT)):sha(p) for p in ext})


def transform(data,mean,scale):
    z=np.array([r["history"] for r in data])
    missing=~np.isfinite(z)
    return np.column_stack([(np.where(missing,mean,z)-mean)/scale,missing.astype(float)])


def standardized(train,test):
    values=np.array([r["history"] for r in train])
    mean=np.array([np.mean(c[np.isfinite(c)]) if np.isfinite(c).any() else 0 for c in values.T])
    scale=np.array([np.std(c[np.isfinite(c)]) if np.isfinite(c).any() else 1 for c in values.T])
    scale[scale<1e-8]=1
    return transform(train,mean,scale),transform(test,mean,scale),dict(mean=mean.tolist(),scale=scale.tolist())


def choices(predictions):
    goals={}
    for g,c in (("inner",60),("outer",70)):
        scores={}
        for method,a in predictions.items():
            assert np.isfinite(a).all()
            vals=np.minimum(np.minimum(a[:,:,0],a[:,:,1]),5-abs(a[:,:,2]-c)).mean(axis=0)
            scores[method]=vals.tolist()
        goals[g]=dict(scores_mm=scores,choices={m:("wide" if s[1]>s[0] else "tight") for m,s in scores.items()})
    return goals
