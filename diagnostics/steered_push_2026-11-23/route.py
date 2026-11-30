"""Geometry of the two steered push candidates. All distances are in metres."""
import numpy as np

REAR_MARK = .021
FRONT_OFFSET = .0304
HALF_SPAN = .012
TAIL = .145
FORWARD = .060
STEER = .061
ALIGN_Y = .022


def setup(seed):
    if seed in (4400,4401):
        sign = 1 if seed == 4400 else -1
        return sign*.022, sign*np.deg2rad(8), sign*.001
    if seed not in range(4410,4418):
        raise ValueError(seed)
    rng = np.random.default_rng(seed)
    stratum = (seed-4410)%4
    return ((1 if stratum%2 else -1)*rng.uniform(.012,.028),
            (1 if stratum//2 else -1)*np.deg2rad(rng.uniform(5,20)),rng.uniform(-.004,.004))


def virtual_marks(front_pair):
    # The front-left (magenta) and front-right (cyan) dots are visible from ahead.
    left,right = np.asarray(front_pair)
    lateral = left-right
    lateral /= np.linalg.norm(lateral)
    forward = np.array([lateral[1], -lateral[0]])
    center = (left+right)/2 - FRONT_OFFSET*forward
    return np.array([center-REAR_MARK*forward,center+REAR_MARK*forward])


def as_pose(found):
    if any(mark is None for mark in found[:2]):
        return [None,None,found[2]]
    return [*virtual_marks(found[:2]),found[2]]


def commands(side, center, pad, basis):
    sign = 1 if side=='left' else -1
    align = np.r_[center + [-.056,-sign*ALIGN_Y],.022]
    phases = [(8,align-pad),(18,[.043,sign*(STEER-.006),0]),(6,[FORWARD-.043,sign*.006,0]),(48,[TAIL,0,0]),
              (8,[0,0,.04]),(8,[0,0,0])]
    actions = []
    for count,offset in phases:
        delta=basis@np.asarray(offset)/count/.0125
        assert np.max(np.abs(delta)) <= .80
        actions.extend([np.r_[delta,[0.,0.,0.,1.]]]*count)
    return np.array(actions)


def read_front(images,projections,origin,frame):
    from measure import detect
    readings=[]
    for camera,projection in projections.items():
        # detect() uses the old top-dot height. Shift its plane to the new front-face dots.
        shifted=origin+frame[:,2]*(.0215-.0308)
        marks=detect(images[camera+'_image'][::-1],projection,shifted,frame)
        post=detect(images[camera+'_image'][::-1],projection,origin,frame)[2]
        readings.append([*marks[:2],post])
    result=[]
    for views in zip(*readings):
        valid=[v for v in views if v is not None]
        result.append(np.mean(valid,axis=0) if valid else None)
    return result
