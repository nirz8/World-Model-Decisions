"""Match the coloured dots using their known spacing and the two calibrated cameras."""
from dataclasses import dataclass
from itertools import product
import numpy as np
from scipy.ndimage import label,find_objects
from wide_route import virtual_marks

@dataclass
class Point:
    xyz: np.ndarray
    residual: float
    views: int

def components(image,project,origin,frame):
    r,g,b=image.astype(float).transpose(2,0,1)
    masks=((r>1.5*g+22)&(b>1.5*g+22),(g>1.45*r+18)&(b>1.45*r+18))
    plane=np.eye(4)[:,[0,1,3]]
    plane[:3]=np.column_stack((frame[:,:2],origin+.0215*frame[:,2]))
    inverse=np.linalg.inv(project@plane)
    result=[]
    for mask in masks:
        labels,_=label(mask)
        dots=[]
        for i,box in enumerate(find_objects(labels),1):
            if box is None:continue
            v,u=np.nonzero(labels[box]==i)
            if not 2<=len(u)<=150:continue
            pixel=np.array([u.mean()+box[1].start+.5,v.mean()+box[0].start+.5])
            local=inverse@np.r_[pixel,1];xy=local[:2]/local[2]
            if -.075<xy[0]<.20 and abs(xy[1])<.12:dots.append((pixel,xy))
        result.append(dots)
    return result

def hypotheses(pair,projections,origin,frame):
    points=[]
    for (a,_),(b,_) in product(*pair):
        rays=[(p[j]-uv[j]*p[2]) for p,uv in zip(projections,(a,b)) for j in (0,1)]
        h=np.linalg.svd(rays)[2][-1]
        if abs(h[3])<1e-9:continue
        h=h/h[3];local=frame.T@(h[:3]-origin)
        err=max(np.linalg.norm((p@h)[:2]/(p@h)[2]-uv) for p,uv in zip(projections,(a,b)))
        if 0<local[2]<.080 and err<=2.5:
            points.append(Point(local,.001*err,2))
    for view in pair:
        points.extend(Point(np.r_[xy,.0215],0.,1) for _,xy in view)
    return points

def stereo(images,projections,origin,frame):
    blobs=[components(im,p,origin,frame) for im,p in zip(images,projections)]
    colors=[hypotheses(pair,projections,origin,frame) for pair in zip(*blobs)]
    candidates=[]
    for magenta,cyan in product(*colors):
        gap=np.linalg.norm(magenta.xyz-cyan.xyz)
        if not .016<=gap<=.031:continue
        cost=abs(.024-gap)+magenta.residual+cyan.residual
        candidates.append((4-magenta.views-cyan.views,cost,magenta,cyan))
    if not candidates:return None,None
    _,_,m,c=min(candidates,key=lambda x:x[:2])
    return virtual_marks([m.xyz[:2],c.xyz[:2]]),[m.views,c.views]
