"""CPU-only compiled-mesh and Panda pad checks; no environment/reset/steps."""
import json
from pathlib import Path
import numpy as np
import mujoco
from wmd.assets import sha256_file
from wmd.targeted_grasp import geometry_targets,compiled_vertices

OUT=Path('/outputs');assets=Path('/opt/robocasa/robocasa/models/assets/objects/objaverse/mug')
rows=[]
for source in sorted(assets.glob('*/model.xml')):
    model=mujoco.MjModel.from_xml_path(str(source));data=mujoco.MjData(model);mujoco.mj_forward(model,data)
    gids=[i for i in range(model.ngeom) if model.geom_group[i]==0]
    points=compiled_vertices(model,data,gids,np.zeros(3),np.eye(3))
    row={'asset':source.parent.name,'xml_sha256':sha256_file(source),'colliders':len(gids)}
    try:row.update(status='resolved',targets=geometry_targets(points))
    except ValueError as exc:row.update(status='unresolved',error=str(exc))
    np.savez_compressed(OUT/(source.parent.name+'.npz'),vertices=points)
    rows.append(row)
    print(json.dumps(row),flush=True)
assert len(rows)==18,'Installed mug catalog changed'
source=Path('/opt/robosuite/robosuite/models/assets/grippers/panda_gripper.xml')
model=mujoco.MjModel.from_xml_path(str(source));data=mujoco.MjData(model)
assert model.nq==2;data.qpos[:]=[.04,-.04];mujoco.mj_forward(model,data)
site=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_SITE,'grip_site')
gids=[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,n) for n in ('finger1_pad_collision','finger2_pad_collision')]
r=data.site_xmat[site].reshape(3,3);pads=np.array([(data.geom_xpos[g]-data.site_xpos[site])@r for g in gids])
mid=pads.mean(axis=0);axis=pads[1]-pads[0];gap=float(np.linalg.norm(axis));axis/=gap
assert abs(axis[0])>.999 and abs(mid[2]+.0036)<1e-5 and .08<gap<.10
pad={'gripper':'PandaGripper','xml_sha256':sha256_file(source),'open_pad_centres_local':pads.tolist(),
     'pad_offset_local':mid.tolist(),'jaw_axis_local':axis.tolist(),'open_pad_center_gap_m':gap}
with (OUT/'report.json').open('x') as f:
    json.dump({'cpu_only':True,'environment_resets':0,'physics_steps':0,'model_calls':0,
               'mujoco_version':mujoco.__version__,'assets':rows,'pad':pad,
               'target_module_sha256':sha256_file('/workspace/src/wmd/targeted_grasp.py'),
               'all_resolved':all(x['status']=='resolved' for x in rows)},f,indent=2);f.write('\n')
assert all(x['status']=='resolved' for x in rows),'CPU target geometry remains unresolved'
print(json.dumps({'geometry_assets':len(rows),'resolved':sum(x['status']=='resolved' for x in rows),'pad':pad}))
