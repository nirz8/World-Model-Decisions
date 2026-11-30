"""Fit the known block and front dots to the two RGB views, ignoring occluding objects."""
from itertools import product
import cv2
import numpy as np
from scipy.ndimage import label,find_objects
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation
from wide_route import virtual_marks

# The block is 60 x 36 x 30 mm. All fit parameters use millimetres and radians.
corners=np.array(list(product((-.030,.030),(-.018,.018),(-.015,.015))))
dots=np.array([[.0304,.012,.0065],[.0304,-.012,.0065]])
mesh=np.vstack((corners,dots))
indices=np.indices((224,224)).transpose(1,2,0)

def clean_component(mask):
    labels,count=label(mask)
    sizes=np.bincount(labels.ravel(),minlength=2);sizes[0]=0
    if sizes.max()<40:return None
    return (labels==sizes.argmax())

def view_data(image):
    r,g,b=image.astype(float).transpose(2,0,1)
    mask=clean_component((r>1.25*g)&(g>1.7*b+8)&(r-b>65))
    if mask is None:return None
    # Near the orange surface, retain isolated, sufficiently chromatic dot pixels.
    near=cv2.dilate(mask.astype('uint8'),np.ones((11,11),'uint8')).astype(bool)
    mag=(r-g>20)&(b-g>12)&(b>r*.65)
    cyan=(g-r>15)&(b-r>12)&(b>g*.67)
    centers=[]
    for color in (mag,cyan):
        membership,n=label(color&near)
        hits=[]
        for i,roi in enumerate(find_objects(membership),1):
            sub=membership[roi]==i
            if not 3<=sub.sum()<=125:continue
            y,x=np.where(sub)
            hits.append((sub.sum(),[x.mean()+roi[1].start+.5,y.mean()+roi[0].start+.5]))
        centers.append(max(hits,key=lambda x:x[0])[1] if hits else None)
    # Solid grey/black gripper and post can occlude the projected block silhouette.
    occ=((np.maximum.reduce([r,g,b])-np.minimum.reduce([r,g,b])<24)|(np.maximum.reduce([r,g,b])<68)|
         ((g>r*1.2)&(g>b*1.2))|mag|cyan)
    yy,xx=np.where(mask);x0=max(0,int(xx.min())-12);x1=min(224,int(xx.max())+13)
    y0=max(0,int(yy.min())-12);y1=min(224,int(yy.max())+13)
    return mask[y0:y1,x0:x1],occ[y0:y1,x0:x1],np.array([x0,y0]),centers,np.array([xx.mean()+.5,yy.mean()+.5])

def fit_box(images,projections,origin,frame):
    views=[view_data(im) for im in images]
    if any(v is None for v in views):return None,None
    # Project table-local geometry. Use masks alone to initialize, with no route or action inputs.
    transform=np.eye(4);transform[:3,:3]=frame;transform[:3,3]=origin
    matrices=[p@transform for p in projections]
    planar=[]
    for m,v in zip(matrices,views):
        h=np.column_stack((m[:,0],m[:,1],m[:,3]+m[:,2]*.02))
        xyz=np.linalg.solve(h,np.r_[v[-1],1]);planar.append(xyz[:2]/xyz[2])
    guess=np.mean(planar,axis=0)*1000
    def evaluate(param,details=False):
        x,y,z,yaw,pitch,roll=param
        local=mesh@Rotation.from_euler('zyx',[yaw,pitch,roll]).as_matrix().T+[x/1000,y/1000,z/1000]
        values=[];total=0
        for m,(mask,occ,offset,centers,_) in zip(matrices,views):
            coords=local@m[:,:3].T+m[:,3];uv=coords[:,:2]/coords[:,2:]
            hull=cv2.convexHull(np.round((uv[:8]-offset-.5)*16).astype('int32'))
            poly=cv2.fillConvexPoly(np.zeros_like(mask,'uint8'),hull,1,shift=4).astype(bool)
            miss=(mask&~poly).sum();extra=(poly&~(mask|occ)).sum()
            seg=(miss+extra)/max(mask.sum(),1)
            errs=[np.linalg.norm(target-pixel) for target,pixel in zip(centers,uv[8:]) if target is not None]
            loss=seg+sum(min(22,e)*.025 for e in errs)
            total+=loss;values.append((seg,errs))
        # The counter supports the block. It can tip or lift in contact with the hand.
        lowest=local[:8,2].min()*1000
        total+=max(0,-lowest-1)*.06+max(0,lowest-3)*.008
        if details:return local,values
        return total
    bounds=[(-80,200),(-125,125),(10,85),(-1.65,1.65),(-1.2,1.2),(-1.2,1.2)]
    x0,y0=guess
    # A multistart search accommodates both upright and tipped blocks.
    seeds=[np.array([x0,y0,z,ang,pitch,roll]) for ang in (-.65,0.,.65) for z,pitch,roll in ((19,0.,0.),(25,.25,-.4),(25,.25,.4))]
    trials=[]
    for seed in sorted(seeds,key=evaluate)[:3]:
        step=np.diag([4,4,3,.16,.15,.15])
        result=minimize(evaluate,seed,method='Nelder-Mead',bounds=bounds,
                        options=dict(initial_simplex=np.vstack([seed,seed+step]),maxiter=240,xatol=.04,fatol=.0008))
        trials.append(result)
    best=min(trials,key=lambda r:r.fun)
    local,metrics=evaluate(best.x,True)
    coverage=[float(seg) for seg,_ in metrics]
    err=[float(v) for _,es in metrics for v in es]
    quality=dict(mask_mismatch=coverage,marker_errors_px=err,parameters=best.x.tolist())
    if max(coverage)>.48 or not err or np.median(err)>5:return None,quality
    return virtual_marks(local[8:,:2]),quality
