"""Measure post clearance and independently bracket the true 3D separation."""
import numpy as np

# The worker writes vertices from a Cartesian product of the box's x, y, z extremes.
EDGES = [(i, i^bit) for i in range(8) for bit in (1,2,4) if i < (i^bit)]


def bounds(corners, center, radius):
    a=corners[:,[i for i,j in EDGES]]
    b=corners[:,[j for i,j in EDGES]]
    d=b-a
    norm2=np.sum(d[:,:,:2]**2,axis=2)
    dot=np.sum((center[:2]-a[:,:,:2])*d[:,:,:2],axis=2)
    t=np.clip(np.divide(dot,norm2,out=np.zeros_like(dot),where=norm2>1e-20),0,1)
    pt=a+t[:,:,None]*d
    radial=np.maximum(0,np.linalg.norm(pt[:,:,:2]-center[:2],axis=2)-radius)
    height=np.maximum(0,np.abs(pt[:,:,2]-center[2])-.0215)
    upper=np.min(np.hypot(radial,height),axis=1)
    # An external point is closest to a projected hull edge. Inside the hull,
    # the unsigned lower bound is zero. The hull is a three-generator zonotope.
    axes = corners[:,[4,2,1],:2]-corners[:,[0],:2]
    normals=np.stack([-axes[:,:,1],axes[:,:,0]],axis=-1)
    rel=corners[:,:,:2]-center[:2]
    proj=np.einsum('tvi,tki->tvk',rel,normals)
    external=np.any((proj.min(axis=1)>1e-12)|(proj.max(axis=1)<-1e-12),axis=1)
    lower=np.where(external,np.min(radial,axis=1),0)
    return lower,upper


def measure(path, record):
    with np.load(path) as z:
        surface=z["surface_m"]
        contact=z["contact_m"]
        corners=z["corners_local_m"]
        center=z["post_local_m"]
        radius=float(z["post_radius_m"])
    n=25*96
    assert surface.shape==contact.shape==(n,) and corners.shape==(n,8,3)
    assert np.isfinite(surface).all() and np.isfinite(corners).all()
    np.testing.assert_allclose(center,[*record["post"],.0215],rtol=0,atol=1e-10)
    assert abs(radius-.012)<1e-12
    detected=np.isfinite(contact)
    np.testing.assert_array_equal(detected.reshape(96,25).any(axis=1),[s["hit"] for s in record["trace"]])
    lo,hi=bounds(corners,center,radius)
    lower,upper=float(lo.min()),float(hi.min())
    native=float(surface.min())
    if detected.any():
        index=int(np.nanargmin(contact))
        gap=float(contact[index])
        source="native_contact"
    elif upper-lower<.00001:
        # In this case the exact minimum is bracketed to better than 0.01 mm.
        index=int(np.argmin(hi))
        gap=(lower+upper)/2
        source="verified_geometric_gap"
    else:
        assert lower-.00005<=native<=upper+.00005,(lower,native,upper)
        index=int(np.argmin(surface))
        gap=native
        source="native_distance_with_geometric_bounds"
    last=record["trace"][-1]
    lane=.075-abs(last["block"][1])
    min_lane=min(lane,float(.075-np.abs(corners[:,:,1].mean(axis=1)).max()))
    line=last["min_x"]-.105
    return dict(post_mm=1000*gap,post_source=source,closest_step=index//25+1,
                first_contact_step=record["first_hit"],final_lane_mm=1000*lane,
                min_lane_over_path_mm=1000*min_lane,finish_mm=1000*line,
                smallest_margin_mm=1000*min(gap,lane,line),native_query_mm=1000*native,
                unsigned_3d_bounds_mm=[1000*lower,1000*upper],
                off_table=any(not r["on"] for r in record["trace"]))
