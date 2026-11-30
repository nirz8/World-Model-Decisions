"""Estimate the vertical bar's horizontal position from calibrated, pre-choice RGB."""
import numpy as np
from PIL import Image


CAMERAS=("robot0_eye_in_hand","robot0_agentview_left","robot0_agentview_right")


def bar_offset(directory,pad,wood):
    planes=[]
    with np.load(directory/"observed.npz") as observation:
        for index,cam in enumerate(CAMERAS):
            p=observation[cam+"_P"][:3]
            rgb=np.asarray(Image.open(directory/(cam+".png")),int)
            r,g,b=rgb.transpose(2,0,1)
            mask=((r-b>22)&(r>1.15*g)&(r>45)) if wood else ((r>=70)&(r<205)&(abs(r-b)<18))
            detections=[]
            for dz in np.linspace(.025,.075,28):
                projected=p@np.r_[pad+[0,0,dz],1.]
                u,v=projected[:2]/projected[2];y=round(v)
                if not 0<=y<mask.shape[0]:
                    continue
                bounds=np.flatnonzero(np.diff(np.r_[False,mask[y],False].astype(int))).reshape(-1,2)
                widthmin,widthmax,radius=(12,74,38) if index==0 else (3,23,15)
                centers=[(first+last-1)/2 for first,last in bounds if widthmin<=last-first<=widthmax]
                if not centers:
                    continue
                mid=min(centers,key=lambda x:abs(x-u))
                if abs(mid-u)>radius:
                    continue
                image_line=np.cross([mid,y,1.],p[:,2])
                plane=image_line@p
                plane=plane[[0,1,3]]/np.linalg.norm(plane[:2])
                if detections and plane[:2]@detections[0][:2]<0:
                    plane=-plane
                detections.append(plane)
            if len(detections)>=10:
                # In local coordinates, opposite camera origins and distances have the same scale.
                loc=np.array([np.r_[e[:2],e[:2]@pad[:2]+e[2]] for e in detections])
                planes.append(np.median(loc,axis=0))
    if len(planes)<2:
        return np.zeros(2),False
    a=np.stack(planes)
    if np.linalg.cond(a[:,:2])>12:
        return np.zeros(2),False
    delta=np.linalg.lstsq(a[:,:2],-a[:,2],rcond=None)[0]
    ok=np.linalg.norm(delta)<.055 and np.max(abs(a[:,:2]@delta+a[:,2]))<.012
    return (delta if ok else np.zeros(2)),bool(ok)
