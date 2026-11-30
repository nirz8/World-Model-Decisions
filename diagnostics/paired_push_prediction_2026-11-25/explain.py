"""Explain the fixed scorer after grading by comparing its three checks with the physical trace."""
import numpy as np
from scipy.spatial import ConvexHull

from forecast import HERE, OUT, PLANS, freeze, read, score
from route import TAIL


def margins(marks,post):
    points=np.array(marks)
    axis=points[1]-points[0]
    axis/=np.linalg.norm(axis)
    normal=np.array([-axis[1],axis[0]])
    center=points.mean(axis=0)
    corners=np.array([center+a*.030*axis+b*.018*normal
                      for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))])
    end=corners+[TAIL,0.]
    path=np.vstack((corners,end))
    hull=ConvexHull(path)
    vertices=path[hull.vertices]
    edges=np.roll(vertices,-1,axis=0)-vertices
    rays=post-vertices
    u=np.clip(np.sum(edges*rays,axis=1)/np.sum(edges**2,axis=1),0,1)
    gap=np.linalg.norm(rays-u[:,None]*edges,axis=1).min()
    if np.all(hull.equations[:,:2]@post+hull.equations[:,2]<=0):
        gap=-gap
    result=dict(post=float(gap-.012),line=float(end[:,0].min()-.105),
                lane=float(.075-abs(center[1])))
    assert abs(min(result.values())-score(points,post))<1e-12
    return {k:round(1000*v,4) for k,v in result.items()}


def main():
    entries=[]
    for r in read(HERE/"results.json")["rows"]:
        i=r["origin"]
        state=[]
        for p in PLANS:
            record=read(OUT/"rollouts/results"/f"{i}-{p}-0"/"result.json")
            post=np.array(record["initial"]["found"][2])
            early=margins(record["endpoint"]["truth"],post)
            final=record["trace"][-1]
            state.append(dict(plan=p,early_margins_mm=early,binding=min(early,key=early.get),
                              collision=record["first_hit"],first_push=record["first_touch"],
                              left_table=not all(t["on"] for t in record["trace"]),
                              actual_lane_margin_mm=round((.075-abs(final["block"][1]))*1000,4),
                              actual_line_margin_mm=round((final["min_x"]-.105)*1000,4)))
        entries.append(dict(origin=i,plans=state))
    freeze(HERE/"score-diagnosis.json",entries)


if __name__=="__main__":
    main()
