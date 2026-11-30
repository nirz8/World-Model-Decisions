"""Calibrated RGB-only tracker and common geometric choice rule. Distances are metres."""
import numpy as np
from scipy.ndimage import label

SIZE=np.array([.030,.018])
MARK=.021
CAM='robot0_agentview_left'


def detect(image, projection, origin, frame):
    # Inputs are upright RGB and fixed camera/table calibration. Pose labels are excluded.
    rgb=image.astype(float)
    r,g,b=rgb.transpose(2,0,1)
    masks=[(r>1.5*g+22)&(b>1.5*g+22), (g>1.45*r+18)&(b>1.45*r+18),
           (g>1.5*r+20)&(g>1.5*b+20)]
    out=[]
    for mask,height in zip(masks,(.0308,.0308,.043)):
        transform=np.column_stack((frame[:,:2],origin+height*frame[:,2]))
        homogeneous=np.vstack((transform,[0,0,1]))
        homography=projection[:3]@homogeneous
        inverse=np.linalg.inv(homography)
        blobs,n=label(mask)
        valid=[]
        for i in range(1,n+1):
            y,x=np.nonzero(blobs==i)
            if not 2<=len(x)<=150: continue
            pos=inverse@np.array([x.mean()+.5,y.mean()+.5,1])
            xy=pos[:2]/pos[2]
            if -.075<xy[0]<.20 and abs(xy[1])<.12:
                valid.append((len(x),xy))
        out.append(max(valid,key=lambda v:v[0])[1] if valid else None)
    return out


def endpoints(center, direction):
    return np.array([center-MARK*direction,center+MARK*direction])


def score(marks,post):
    from scipy.spatial import ConvexHull
    center=marks.mean(axis=0)
    axis=marks[1]-marks[0]
    axis=axis/np.linalg.norm(axis)
    perp=np.array([-axis[1],axis[0]])
    rect=np.array([center+i*SIZE[0]*axis+j*SIZE[1]*perp for i in (-1,1) for j in (-1,1)])
    terminal=rect+[.115,0]
    swept=np.vstack((rect,terminal))
    hull=ConvexHull(swept)
    poly=swept[hull.vertices]
    v=np.roll(poly,-1,axis=0)-poly
    u=np.clip(((post-poly)*v).sum(axis=1)/(v*v).sum(axis=1),0,1)
    gap=np.linalg.norm(post-poly-u[:,None]*v,axis=1).min()
    if np.all(hull.equations[:,:2]@post+hull.equations[:,2]<=0):
        gap=-gap
    return float(min(gap-.012,terminal[:,0].min()-.105,.075-abs(center[1])))
