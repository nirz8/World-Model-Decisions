"""Geometry-targeted diagnostic grasps; privileged proposer, no learned policy."""
ORIGINS=(218,219,220,221)
PLANS=('base_hold','body_target','handle_target')
PHASES=((12,'open_retreat'),(32,'align'),(52,'descend'),(68,'close'),(88,'lift'),(96,'hold'))


def require_protocol(p):
    expected={'schema':'wmd.targeted-grasp.v1','origins':list(ORIGINS),'plans':list(PLANS),
              'repeats':2,'prefix_commands':96,'calibration_commands':96,
              'retreat_m':.10,'pregrasp_clearance_m':.10,'lift_m':.06,
              'translation_scale_m':.05,'rotation_scale_rad':.5,'maximum_command':.8,
              'body_below_rim_m':.012,'handle_outer_band_m':.012,
              'simulator_jobs_maximum':24,'per_job_timeout_seconds':180,
              'coordinator_timeout_seconds':4800,'model_calls':0,'full_task_trials':0,
              'geometry_privileged_proposer':True,'outcome_driven_tuning':False}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Changed targeted-grasp contract')


def geometry_targets(vertices):
    """Deterministic local body/outer-handle targets from collision vertices."""
    import numpy as np
    p=np.unique(np.round(np.asarray(vertices,dtype=np.float64),7),axis=0)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<20 or not np.isfinite(p).all():raise ValueError('Invalid mug mesh')
    lo,hi=p.min(axis=0),p.max(axis=0);height=hi[2]-lo[2]
    if not .02<height<.30:raise ValueError('Unexpected mug height')
    # Whole-cloud XY projection includes rim/base rings even for sparse meshes.
    xy_all=np.unique(p[:,:2],axis=0);rng=np.random.default_rng(20261112);best=None
    for _ in range(512):
        q=xy_all[rng.choice(len(xy_all),3,replace=False)]
        a=2*(q[1:]-q[0]);b=(q[1:]**2).sum(axis=1)-(q[0]**2).sum()
        if abs(np.linalg.det(a))<1e-10:continue
        center=np.linalg.solve(a,b);r=float(np.linalg.norm(q[0]-center))
        if not .02<r<.075:continue
        error=np.abs(np.linalg.norm(xy_all-center,axis=1)-r);mask=error<=.002
        angles=np.arctan2((xy_all-center)[mask,1],(xy_all-center)[mask,0])
        if len(np.unique((angles+np.pi)//(2*np.pi/12)))<9:continue
        score=(int(mask.sum()),-float(error[mask].mean()))
        if best is None or score>best[0]:best=(score,center,r,mask)
    if best is None:raise ValueError('Body circle not geometrically resolved')
    circle_points=xy_all[best[3]]
    fit=np.linalg.lstsq(np.c_[2*circle_points,np.ones(len(circle_points))],(circle_points**2).sum(axis=1),rcond=None)[0]
    center=fit[:2]
    mid=p[(p[:,2]>=lo[2]+.2*height)&(p[:,2]<=lo[2]+.8*height)]
    xy=mid[:,:2]-center
    angles=np.arange(128)*2*np.pi/128;directions=np.c_[np.cos(angles),np.sin(angles)]
    all_xy=p[:,:2]-center
    projections=all_xy@directions.T;asymmetry=projections.max(axis=0)+projections.min(axis=0)
    radial=directions[int(np.argmax(asymmetry))]
    projected=xy@radial;opposite=all_xy[all_xy@radial<0]
    radius=float(np.max(np.linalg.norm(opposite,axis=1)))
    handle=mid[projected>=radius+.004]
    if len(handle)<4:raise ValueError('Handle protrusion not geometrically resolved')
    extent=(handle[:,:2]-center)@radial
    bar=handle[extent>=extent.max()-.012]
    handle_point=np.median(bar,axis=0)
    body_z=hi[2]-min(.012,.2*height)
    opposite_support=float(np.min(all_xy@radial))
    body_point=np.r_[center+(opposite_support+.002)*radial,body_z]
    tangent=np.array([-radial[1],radial[0],0.])
    return {'body_point':body_point.tolist(),'handle_point':handle_point.tolist(),
            'body_jaw_axis_local':np.r_[radial,0.].tolist(),'handle_jaw_axis_local':tangent.tolist(),
            'radial_axis_local':np.r_[radial,0.].tolist(),
            'height_m':float(height),'body_radius_m':radius,'body_diameter_m':2*radius,
            'handle_bar_width_m':float(np.ptp(bar@tangent)),
            'bounds_min':lo.tolist(),'bounds_max':hi.tolist(),'unique_collision_vertices':len(p),
            'body_circle_inliers':int(best[0][0]),'body_circle_radius_m':float(best[2]),
            'handle_vertices':len(handle),'outer_bar_vertices':len(bar)}


def compiled_vertices(model,data,geom_ids,object_position,object_rotation):
    """Compiled geom-frame vertices -> object body frame, including mesh offsets."""
    import mujoco
    import numpy as np
    clouds=[]
    for gid in geom_ids:
        if int(model.geom_type[gid])!=int(mujoco.mjtGeom.mjGEOM_MESH):raise ValueError('Non-mesh mug collider')
        mesh=int(model.geom_dataid[gid]);start=int(model.mesh_vertadr[mesh]);count=int(model.mesh_vertnum[mesh])
        vertices=np.asarray(model.mesh_vert[start:start+count],dtype=np.float64)
        world=vertices@np.asarray(data.geom_xmat[gid]).reshape(3,3).T+data.geom_xpos[gid]
        clouds.append((world-object_position)@object_rotation)
    return np.concatenate(clouds)


def world_grasp(targets,plan,object_position,object_rotation,current_eef_rotation,pad_offset_local):
    import numpy as np
    from scipy.spatial.transform import Rotation
    if plan not in PLANS[1:]:raise ValueError('Unknown target recipe')
    position=np.asarray(object_position);rotation=np.asarray(object_rotation)
    grasp=position+rotation@np.asarray(targets['body_point' if plan=='body_target' else 'handle_point'])
    x=rotation@np.asarray(targets['body_jaw_axis_local' if plan=='body_target' else 'handle_jaw_axis_local']);x/=np.linalg.norm(x)
    z=-rotation[:,2];z/=np.linalg.norm(z);y=np.cross(z,x);y/=np.linalg.norm(y);x=np.cross(y,z)
    orientations=[np.column_stack((x,y,z)),np.column_stack((-x,-y,z))]
    desired=min(orientations,key=lambda r:Rotation.from_matrix(r@np.asarray(current_eef_rotation).T).magnitude())
    # grip_site is slightly beyond the midpoint of the finger pads.
    eef=grasp-desired@np.asarray(pad_offset_local)
    return eef,desired,grasp


def pose_command(target_position,target_rotation,current_position,current_rotation,controller_rotation,grip):
    import numpy as np
    from scipy.spatial.transform import Rotation
    position=np.asarray(current_position);rotation=np.asarray(current_rotation);frame=np.asarray(controller_rotation)
    error=np.asarray(target_position)-position
    angular_world=Rotation.from_matrix(np.asarray(target_rotation)@rotation.T).as_rotvec()
    action=np.r_[np.clip(frame.T@error/.05,-.8,.8),np.clip(frame.T@angular_world/.5,-.8,.8),float(grip)]
    if action.shape!=(7,) or not np.isfinite(action).all():raise ValueError('Invalid pose command')
    return action


def phase(index):
    if not 0<=index<96:raise ValueError('Invalid targeted-grasp index')
    return next(name for end,name in PHASES if index<end)
