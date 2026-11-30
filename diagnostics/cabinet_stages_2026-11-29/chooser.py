"""Small paired direct choosers and an image-only readout for measured door motion."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.distance import cdist


ROUTES=("keep","reseat")
CAMERAS=("robot0_eye_in_hand","robot0_agentview_left","robot0_agentview_right")


def read(path):
    return json.loads(path.read_text())


def present(base, enc, seed):
    d=base/str(seed)
    common=d/("prepare" if (d/"prepare/before.json").is_file() else "keep")
    meta=read(common/"before.json")
    with np.load(common/"plans.npz") as z:
        h=z["history"][[95,104,111,119,127]]
        cmd=np.r_[z["keep"].ravel(),z["reseat"].ravel(),z["common"][-32:].ravel()]
        arm=(h[:,:3]-h[-1,:3]).flatten()/.02
        joints=h[:,7:9].flatten()/.02
        rotations=(h[:,3:7]-h[-1,3:7]).flatten()/.1
    fixture=float(meta["fixture"]=="right")
    geometry=np.r_[fixture, np.array(meta["correction_m"])/.02,meta["wrist"]["readable"],
                   joints,arm,rotations,h[-1,:3],h[-1,3:7]]
    with np.load(enc/f"{seed}.npz") as cached:
        latent=cached["feature"].ravel()
        copied=cached["decoded"]
    return dict(geom=geometry,commands=cmd,latent=latent,fixture=fixture,copied=copied,
                sha=meta["state_and_plans_sha"])


def targets(base,seed,deadline):
    y,properties=[],[]
    for route in ROUTES:
        r=read(base/str(seed)/route/"result.json")
        s=r["trace"][32]
        both=all(any(f"finger{j}_" in n for n in s["contacts"]) for j in (1,2))
        native=any(t["success"] for t in r["trace"][:deadline+1])
        y.append(float(native))
        properties.append([s["opening"],float(both)])
    return np.array(y),np.array(properties)


def distance(train, query):
    sq=cdist(train,train,"sqeuclidean")
    pairs=sq[np.triu_indices(len(train),1)]
    scale=np.median(pairs[pairs>1e-8]) if np.any(pairs>1e-8) else 1.
    return sq/scale,cdist(query,train,"sqeuclidean")/scale


def direct_scores(train, labels, query, method):
    if method in ("keep","reseat"):
        return np.tile([1.,0.] if method=="keep" else [0.,1.],(len(query),1))
    if method=="prior":
        return np.tile((labels.sum(0)+1)/(len(labels)+2),(len(query),1))
    if method in ("grip","grip-right"):
        def stay(s):
            # geom[1:3] is the measured horizontal wrist-to-bar correction in units of 20 mm.
            return (method=="grip" or s["fixture"]==1) and np.linalg.norm(s["geom"][1:3])<=.75
        out=[]
        for s in query:
            decision=stay(s)
            like=np.array([stay(r)==decision and r["fixture"]==s["fixture"] for r in train])
            rates=(labels[like].sum(0)+1)/(like.sum()+2)
            high,low=max(rates),min(rates)
            if high==low:
                high+=.005;low-=.005
            out.append([high,low] if decision else [low,high])
        return np.asarray(out)
    if method=="fixture":
        out=[]
        for q in query:
            rows=[i for i,s in enumerate(train) if s["fixture"]==q["fixture"]]
            out.append(labels[rows].mean(0) if rows else labels.mean(0))
        return np.array(out)
    family,width=method.split("-")
    groups={"geometry":["geom"],"commands":["geom","commands"],"visual":["geom","commands","latent"]}[family]
    kd=np.zeros((len(train),len(train)));z=np.zeros((len(query),len(train)))
    for k in groups:
        a,b=distance(np.stack([r[k] for r in train]),np.stack([r[k] for r in query]))
        kd+=a/len(groups);z+=b/len(groups)
    kernel=np.exp(-kd/float(width));test=np.exp(-z/float(width))
    average=labels.mean(0)
    weights=np.linalg.solve(kernel+.18*np.eye(len(train)),labels-average)
    return np.clip(average+test@weights,0,1)


METHODS=("keep","reseat","prior","fixture","grip","grip-right","geometry-0.4","geometry-1.5","commands-0.4","commands-1.5",
         "visual-0.4","visual-1.5")


def loo_direct(train,labels):
    idx=np.arange(len(train))
    result={}
    for m in METHODS:
        pred=[]
        for i in idx:
            keep=idx!=i
            pred.extend(direct_scores([x for j,x in enumerate(train) if keep[j]],labels[keep],[train[i]],m))
        pred=np.stack(pred)
        correct=int(labels[idx,pred.argmax(1)].sum())
        result[m]=(correct,float(np.mean((pred-labels)**2)),pred)
    best=min(METHODS,key=lambda m:(-result[m][0],result[m][1],METHODS.index(m)))
    return best,result


def thumbnail(image,size):
    return np.asarray(Image.fromarray(image).resize(size,Image.Resampling.BOX),float).ravel()/255


def image_features(images, current):
    # Use the handle/door region of both exterior cameras and the jaw area of the wrist.
    patches=[]
    for cam,(x0,y0,x1,y1) in enumerate(((28,42,202,199),(38,0,221,116),(0,0,192,122))):
        p=images[cam,y0:y1,x0:x1]
        q=current[cam,y0:y1,x0:x1]
        compact=thumbnail(p,(18,16))
        change=compact-thumbnail(q,(18,16))
        patches.append(np.r_[compact,change])
    return np.stack(patches)


def measured_images(train_x,train_y,query_x):
    # Read normalized hinge opening and bilateral contact from camera inputs only.
    a=np.zeros((len(train_x),len(train_x)));b=np.zeros((len(query_x),len(train_x)))
    for cam in range(3):
        ca,cb=distance(train_x[:,cam],query_x[:,cam])
        a+=ca/3;b+=cb/3
    # Near-neighbor interpolation with shrinkage fitted only to development telemetry.
    avg=train_y.mean(0)
    w=np.linalg.solve(np.exp(-a/.45)+.06*np.eye(len(a)),train_y-avg)
    return avg+np.exp(-b/.45)@w


def correction_features(direct,phys,fixtures):
    # The same five physical quantities and direct scores are used for real and generated views.
    rows=[]
    for score,q,right in zip(direct,phys,fixtures):
        opening=q[:,0]/.15
        contact=q[:,1]
        rows.append(np.r_[1.,score[0]-score[1],opening,contact,
                          opening*contact,(opening[0]-opening[1])*right,(contact[0]-contact[1])*right])
    return np.stack(rows)


def fit_correction(x,labels,direct):
    margin=direct[:,0]-direct[:,1]
    residual=labels[:,0]-labels[:,1]-margin
    return np.linalg.solve(x.T@x+3.*np.eye(x.shape[1]),x.T@residual)


def corrected(direct,phys,fixtures,w):
    return direct[:,0]-direct[:,1]+correction_features(direct,phys,fixtures)@w
