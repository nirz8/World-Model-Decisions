"""For each action, predict the two end points seen at step 32 using the initial camera pose."""
import numpy as np
from scipy.spatial import ConvexHull

from route import ALIGN_Y, FORWARD, REAR_MARK, STEER, TAIL

SIDES=('left','right')


def pose_after(marks,change):
    points=np.asarray(marks)
    head=points[1]-points[0]
    yaw=np.arctan2(head[1],head[0])+change[2]
    axis=REAR_MARK*np.array([np.cos(yaw),np.sin(yaw)])
    center=points.mean(axis=0)+change[:2]
    return np.stack([center-axis,center+axis])


def measured_change(before,after):
    start,end=np.asarray(before),np.asarray(after)
    a=start[1]-start[0]
    b=end[1]-end[0]
    angle=np.arctan2(a[0]*b[1]-a[1]*b[0], a@b)
    return np.r_[end.mean(axis=0)-start.mean(axis=0),angle]


def score(points,post):
    points=np.asarray(points)
    axis=points[1]-points[0]
    axis/=np.linalg.norm(axis)
    normal=np.array([-axis[1],axis[0]])
    center=points.mean(axis=0)
    box=np.array([center+a*.030*axis+b*.018*normal for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))])
    end=box+[TAIL,0]
    footprint=np.concatenate([box,end])
    hull=ConvexHull(footprint)
    vertices=footprint[hull.vertices]
    edge=np.roll(vertices,-1,axis=0)-vertices
    to_post=np.asarray(post)-vertices
    u=np.clip((edge*to_post).sum(axis=1)/(edge**2).sum(axis=1),0,1)
    gap=np.linalg.norm(to_post-u[:,None]*edge,axis=1).min()
    if (hull.equations[:,:2]@post+hull.equations[:,2]<=0).all():gap=-gap
    return float(min(gap-.012,end[:,0].min()-.105,.075-abs(center[1])))


def rank(by_side):
    return max(SIDES,key=by_side.__getitem__)


def predict(initial,model):
    if any(x is None for x in initial):
        return dict(readable=False,choices={k:'left' for k in ('away','straight','command','forecast')})
    start,post=np.array(initial[:2]),initial[2]
    away='right' if post[1]>=start[:,1].mean() else 'left'
    straight=pose_after(start,[FORWARD,0,0])
    forecast={s:pose_after(start,model[s]) for s in SIDES}
    nominal={s:pose_after(start,[FORWARD,sign*(STEER-ALIGN_Y),0]) for s,sign in zip(SIDES,(1,-1))}
    command_scores={s:score(pts,post) for s,pts in nominal.items()}
    scores={s:score(pts,post) for s,pts in forecast.items()}
    return dict(readable=True,choices=dict(away=away,straight='left',command=rank(command_scores),forecast=rank(scores)),
                straight=straight.tolist(),command={s:v.tolist() for s,v in nominal.items()},forecast={s:v.tolist() for s,v in forecast.items()},
                scores=scores,straight_score=score(straight,post))
