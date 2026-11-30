"""Cross-check substep post gaps by taking each projected box's convex hull."""
from pathlib import Path
import json

import numpy as np
from scipy.spatial import ConvexHull

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/"outputs"/HERE.name


def hull_gap(vertices,point,radius):
    hull=ConvexHull(vertices)
    if np.all(hull.equations[:,:2]@point+hull.equations[:,2]<=0):
        return 0.
    a=vertices[hull.vertices]
    edges=np.roll(a,-1,axis=0)-a
    t=np.clip(np.sum((point-a)*edges,axis=1)/np.sum(edges**2,axis=1),0,1)
    return max(0.,np.linalg.norm(point-a-t[:,None]*edges,axis=1).min()-radius)


def main():
    rows=json.loads((HERE/"results.json").read_text())["rows"]
    errors=[]; disagreement=[]; clear=0
    for row in rows:
        for plan,physical in row["physical"].items():
            path=OUT/"rollouts/results"/f"{row['origin']}-{plan}-0"/"clearance.npz"
            with np.load(path) as z:
                point=z["post_local_m"][:2]
                radius=float(z["post_radius_m"])
                smallest=min(hull_gap(v[:,:2],point,radius) for v in z["corners_local_m"])
            errors.append(abs(smallest*1000-physical["unsigned_3d_bounds_mm"][0]))
            if physical["first_contact_step"] is None:
                clear+=1
                disagreement.append(abs(physical["post_mm"]-physical["native_query_mm"]))
                lo,hi=physical["unsigned_3d_bounds_mm"]
                assert lo-.05<=physical["post_mm"]<=hi+.05
    assert max(errors)<1e-7,max(errors)
    control=OUT/"clearance-control/results"
    assert json.loads((control/"finished.json").read_text())==[[4800,"tight",0],[4800,"wide",0]]
    for plan in ("tight","wide"):
        name=f"4800-{plan}-0"
        before=control/name
        after=OUT/"rollouts/results"/name
        np.testing.assert_array_equal(np.load(before/"commands.npy"),np.load(after/"commands.npy"))
        assert json.loads((before/"result.json").read_text())==json.loads((after/"result.json").read_text())
    print("runs",len(errors),"clear",clear,"max hull discrepancy mm",max(errors),
          "raw query off by >1 mm on contact-free pushes",sum(d>1 for d in disagreement),
          "two instrumentation-off replays exact")

if __name__=="__main__":
    main()
