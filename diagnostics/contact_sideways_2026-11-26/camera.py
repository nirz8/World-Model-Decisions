"""Attribute lateral error using the saved images, projection matrices and oriented block corners."""
import ast
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
CONTACT=HERE.with_name("contact_observation_2026-11-26")
sys.path.insert(0,str(CONTACT))
from evidence import DEV,TEST,FRONT,previous,probe_dir,read,freeze,sha,views
from wide_route import FRONT_OFFSET,HALF_SPAN,virtual_marks
from measure import detect

HEIGHT=.0215
DOTS=np.array([[FRONT_OFFSET,HALF_SPAN,.0065],[FRONT_OFFSET,-HALF_SPAN,.0065]])


def project(P,xyz):
    uv=P@np.r_[xyz,1.]
    return uv[:2]/uv[2]


def intersect(P,uv,height):
    H=np.column_stack((P[:,0],P[:,1],P[:,3]+height*P[:,2]))
    point=np.linalg.solve(H,np.r_[uv,1.])
    return point[:2]/point[2]


def stereo(mats,pts):
    B=np.vstack([uv[k]*P[2]-P[k] for P,uv in zip(mats,pts) for k in (0,1)])
    _,_,vh=np.linalg.svd(B)
    return vh[-1,:3]/vh[-1,3]


def dot_positions(corners):
    center=corners.mean(axis=0)
    axes=np.stack([(corners[k]-corners[0])/length for k,length in ((4,.060),(2,.036),(1,.030))])
    np.testing.assert_allclose(axes@axes.T,np.eye(3),rtol=0,atol=1e-10)
    return center,center+DOTS@axes


def front(dots):
    return np.asarray(dots).mean(axis=0)


def center(dots):
    return virtual_marks(np.asarray(dots)).mean(axis=0)


def log_truth(d,t):
    with d.with_suffix(".log").open() as f:
        for line in f:
            if line.startswith(f"VIEW {t} "):
                return np.array(ast.literal_eval("[["+line.rsplit(" [[",1)[1]))
    raise ValueError(f"Missing saved landmarks at {d}, step {t}")


def frame_record(i,t,corners):
    d=probe_dir(i)
    sg=1 if i%2 else -1
    cal=read(d/"calibration.json")
    origin,basis=np.array(cal["origin"]),np.array(cal["frame"])
    transform=np.eye(4)
    transform[:3,:3],transform[:3,3]=basis,origin
    true_centre,true=dot_positions(corners)
    prefix=read(d/"prefix.json")
    np.testing.assert_allclose(true_centre,prefix["trace"][t-1]["block"],atol=1e-12,rtol=0)
    np.testing.assert_allclose(virtual_marks(true[:,:2]),log_truth(d,t),atol=1e-12,rtol=0)
    if t==16:
        np.testing.assert_allclose(true[:,:2],prefix["snapshot"]["raw_truth"],atol=1e-12,rtol=0)
    measured=[[],[]]
    ideal_on_plane=[[],[]]
    measured_at_height=[[],[]]
    rays=[[],[]]
    proj_mats=[]
    view_centres={}
    visibility=[]
    with np.load(d/f"obs{t}.npz") as z:
        for camera,key in zip(FRONT,("projection","projection_right")):
            P=z[key][:3]@transform
            proj_mats.append(P)
            raw=detect(z[camera+"_image"][::-1],z[key],origin+basis[:,2]*(HEIGHT-.0308),basis)[:2]
            availability=[]
            for j,xy in enumerate(raw):
                if xy is None:
                    availability.append(None)
                    continue
                ideal=project(P,true[j])
                uv=project(P,[*xy,HEIGHT])
                np.testing.assert_allclose(intersect(P,uv,HEIGHT),xy,atol=1e-12,rtol=0)
                measured[j].append(xy)
                ideal_on_plane[j].append(intersect(P,ideal,HEIGHT))
                measured_at_height[j].append(intersect(P,uv,true[j,2]))
                rays[j].append(uv)
                availability.append(dict(uv=uv.tolist(),true_uv=ideal.tolist(),offset_px=(uv-ideal).tolist()))
            visibility.append(availability)
            view_centres[camera]=None if any(v is None for v in raw) else 1000*sg*float(center(raw)[1])
    def fused(v):
        return np.array([np.mean(points,axis=0) for points in v])
    assert all(len(v)>0 for v in measured)
    obs=fused(measured)
    np.testing.assert_allclose(1000*sg*center(obs)[1],1000*views(d,t,cal,sg)[1],atol=1e-8)
    ideal=fused(ideal_on_plane)
    both=all(len(points)==2 for points in measured)
    stereo_xy=np.array([stereo(proj_mats,points)[:2] for points in rays]) if both else None
    items={"actual":true_centre[1],"perfect_xy":center(true[:,:2])[1],"perfect_pixels":center(ideal)[1],
           "camera":center(obs)[1],"known_height":center(fused(measured_at_height))[1]}
    # Separate the observed error in the front midpoint from the lever arm used to estimate the centre.
    for k,dots in (("actual",true[:,:2]),("camera",obs),("perfect_pixels",ideal)):
        items[k+"_mid"]=front(dots)[1]
        items[k+"_yaw_offset"]=center(dots)[1]-front(dots)[1]
    y={k:float(1000*sg*v) for k,v in items.items()}
    y.update(view_centres)
    y["stereo"]=float(1000*sg*center(stereo_xy)[1]) if both else None
    return dict(y_mm=y,visibility=visibility,true_dot_heights_mm=(1000*true[:,2]).tolist())


def stats(rows,interval):
    starts=[]
    for r in rows:
        a,b=(r["frames"][str(t)]["y_mm"] for t in (interval,16))
        starts.append({k:b[k]-v if v is not None and b[k] is not None else None for k,v in a.items()})
    summaries={}
    for key in ("camera","perfect_xy","perfect_pixels","known_height","stereo",*FRONT):
        v=np.array([[s[key],s["actual"]] for s in starts if s[key] is not None])
        if len(v):
            err=v[:,0]-v[:,1]
            summaries[key]=dict(n=len(v),mae=float(np.abs(err).mean()),bias=float(err.mean()),
                                corr=float(np.corrcoef(v.T)[0,1]) if len(v)>1 else None)
    ds=lambda a,b: np.array([s[a]-s[b] for s in starts])
    components={"planar_geometry":ds("perfect_xy","actual"),"plane_height":ds("perfect_pixels","perfect_xy"),
                "image_midpoint":ds("camera_mid","perfect_pixels_mid"),
                "image_direction":ds("camera_yaw_offset","perfect_pixels_yaw_offset")}
    signed=ds("camera","actual")
    np.testing.assert_allclose(sum(components.values()),signed,atol=1e-11,rtol=0)
    return dict(estimates=summaries,components={k:dict(bias=float(a.mean()),mean_abs=float(abs(a).mean()),
                rms=float(np.sqrt((a*a).mean()))) for k,a in components.items()})


def main():
    rows=[]
    for i in DEV+TEST:
        path=previous(i)/"rollouts/results"/f"{i}-wide-0/clearance.npz"
        with np.load(path) as z:
            corners=z["corners_local_m"][[25*t-1 for t in (12,14,16)]]
        rows.append(dict(origin=i,frames={str(t):frame_record(i,t,c) for t,c in zip((12,14,16),corners)}))
    ref=read(CONTACT/"prefix-audit.json")
    for r,old in zip(rows,ref["rows"],strict=True):
        assert old["origin"]==r["origin"]
        for key,col in (("camera","measured_mm"),("actual","physical_mm")):
            a,b,c=(r["frames"][str(t)]["y_mm"][key] for t in (12,14,16))
            np.testing.assert_allclose([c-a,c-b],old[col][1:],atol=1e-9,rtol=0)
    summary={}
    for subset,ids in (("development",DEV),("test",TEST),("right",[i for i in TEST if i%2==0]),
                       ("left",[i for i in TEST if i%2==1])):
        group=[r for r in rows if r["origin"] in ids]
        summary[subset]={str(t):stats(group,t) for t in (12,14)}
    freeze(HERE/"camera-results.json",dict(rows=rows,summary=summary,reference_sha=sha(CONTACT/"prefix-audit.json")))
    print(summary["test"]["12"])


if __name__=="__main__":
    main()
