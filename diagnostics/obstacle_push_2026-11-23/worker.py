"""Replay staged Panda pushes in a fixed RoboCasa kitchen, including substep contact records."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from robocasa.environments.kitchen.kitchen import Kitchen
from robosuite.utils.camera_utils import get_camera_transform_matrix
from wmd.adapters.robocasa import RoboCasaSimulator
from wmd.targeted_grasp import pose_command
from measure import CAM, MARK, detect

SEED=int(sys.argv[1]); SIDE=sys.argv[2]; REP=int(sys.argv[3])
OUT=Path('/outputs')/f'{SEED}-{SIDE}-{REP}'
OUT.mkdir()
CAMERAS=(CAM,'robot0_agentview_right','robot0_eye_in_hand')
INSTRUCTION='Push the block past the post and over the finish line.'
def fmt(values):
    return ' '.join(f'{x:.12g}' for x in values)

def setup(seed):
    rng=np.random.default_rng(seed)
    stratum=(seed-4100)%4
    post=(1 if stratum%2 else -1)*rng.uniform(.012,.028)
    yaw=(1 if stratum//2 else -1)*np.deg2rad(rng.uniform(5,20))
    return post,yaw,rng.uniform(-.004,.004)

class ObstaclePush(Kitchen):
    def _setup_kitchen_references(self):
        super()._setup_kitchen_references()
        self.worktop=next(f for k,f in self.fixtures.items() if k.startswith('counter_main'))
        self.init_robot_base_pos=self.worktop
    def _get_obj_cfgs(self):
        return []
    def _load_model(self):
        super()._load_model()
        fx=self.worktop
        rot=Rotation.from_euler('z',fx.rot).as_matrix()
        self.frame=rot@Rotation.from_euler('z',90,degrees=True).as_matrix()
        self.origin=np.asarray(fx.pos)+rot@np.array([0,-fx.size[1]/2+.205,fx.size[2]/2])
        post,yaw,jitter=setup(SEED)
        world=self.model.worldbody
        def body(name,position,angle=0):
            q=Rotation.from_matrix(self.frame@Rotation.from_euler('z',angle).as_matrix()).as_quat()[[3,0,1,2]]
            return ET.SubElement(world,'body',name=name,pos=fmt(self.origin+self.frame@position),quat=fmt(q))
        block=body('pushblock',[0,jitter,.016],yaw)
        ET.SubElement(block,'freejoint',name='pushjoint')
        inertia=.070/3*np.array([.018**2+.015**2,.030**2+.015**2,.030**2+.018**2])
        ET.SubElement(block,'inertial',pos='0 0 0',mass='.070',diaginertia=fmt(inertia))
        ET.SubElement(block,'geom',name='pushbox',type='box',size='.030 .018 .015',mass='.070',friction='.55 .005 .0001',rgba='.92 .59 .12 1',group='1')
        for name,x,color in [('magenta',-MARK,'1 .01 .95 1'),('cyan',MARK,'.01 1 1 1')]:
            ET.SubElement(block,'geom',name=name,type='cylinder',pos=fmt([x,0,.01545]),size='.006 .00035',rgba=color,group='1',contype='0',conaffinity='0',mass='0')
        obstacle=body('pushpost',[.09,post,.0215])
        ET.SubElement(obstacle,'geom',name='fixedpost',type='cylinder',size='.012 .0215',rgba='.16 .20 .15 1',group='1')
        ET.SubElement(obstacle,'geom',name='postmark',type='cylinder',pos='0 0 .02165',size='.006 .00015',rgba='.015 1 .015 1',group='1',contype='0',conaffinity='0')
        for name,xy,extent in [('finish',[.105,0],[.001,.075]),('railL',[.136,.075],[.032,.001]),('railR',[.136,-.075],[.032,.001])]:
            marker=body(name,[*xy,.0001])
            ET.SubElement(marker,'geom',type='box',size=fmt([*extent,.0001]),rgba='.08 .13 .25 1',group='1',contype='0',conaffinity='0')
    def get_ep_meta(self):
        result=super().get_ep_meta()
        result['lang']=INSTRUCTION
        return result

def jhash(arr):
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()

def main():
    sim=RoboCasaSimulator(task='ObstaclePush')
    try:
        sim.reset(902)
        e=sim.env;m=e.sim.model;d=e.sim.data
        robot=e.robots[0];site=robot.eef_site_id['right']
        origin,frame=e.origin,e.frame
        box=m.geom_name2id('pushbox');post=m.geom_name2id('fixedpost')
        controller=robot.part_controllers['right']
        pads=[i for i in range(m.ngeom) if 'pad_collision' in (m.geom_id2name(i) or '') and 'finger' in m.geom_id2name(i)]
        assert len(pads)==2,pads
        def local(world): return (np.asarray(world)-origin)@frame
        def pad(): return d.geom_xpos[pads].mean(axis=0)
        def orient(): return d.site_xmat[site].reshape(3,3).copy()
        z=-frame[:,2];x=frame[:,0];y=np.cross(z,x)
        orientations=[np.column_stack((i*x,i*y,z)) for i in (1,-1)]
        desired=min(orientations,key=lambda a:Rotation.from_matrix(a@orient().T).magnitude())
        # Re-aim the left camera before the start. Its fixed extrinsics are shared by all plans.
        cam=m.camera_name2id(CAM)
        pb=m.cam_bodyid[cam]
        pos=origin+frame@np.array([.365,.125,.215])
        look=origin+frame@np.array([.045,0,.018])-pos
        look/=np.linalg.norm(look)
        right=np.cross(look,[0,0,1]);right/=np.linalg.norm(right)
        basis_cam=np.column_stack((right,np.cross(right,look),-look))
        parent=d.body_xmat[pb].reshape(3,3)
        m.cam_pos[cam]=parent.T@(pos-d.body_xpos[pb])
        m.cam_quat[cam]=Rotation.from_matrix(parent.T@basis_cam).as_quat()[[3,0,1,2]]
        m.cam_fovy[cam]=40.
        e.sim.forward()
        # Static inverse kinematics is used only to construct the common pre-contact state.
        # Set the actual pad midpoint so neither branch touches the object during positioning.
        for _ in range(14):
            sim.step([0,0,0,0,0,0,1])
        qi=robot._ref_arm_joint_pos_indexes
        vi=robot._ref_arm_joint_vel_indexes
        site_name=m.site_id2name(site)
        target_pad=origin+frame@np.array([-.070,0,.022])
        joint_ids=[int(m.dof_jntid[j]) for j in vi]
        for _ in range(180):
            ang=Rotation.from_matrix(desired@orient().T).as_rotvec()
            diff=np.r_[target_pad-pad(),ang]
            if np.linalg.norm(diff[:3])<.0004 and np.linalg.norm(ang)<.008:break
            jac=np.vstack((d.get_site_jacp(site_name).reshape(3,-1)[:,vi],
                           d.get_site_jacr(site_name).reshape(3,-1)[:,vi]))
            dq=jac.T@np.linalg.solve(jac@jac.T+.0002*np.eye(6),diff)
            d.qpos[qi]=np.clip(d.qpos[qi]+np.clip(dq,-.08,.08),m.jnt_range[joint_ids,0]+.003,m.jnt_range[joint_ids,1]-.003)
            d.qvel[vi]=0.
            e.sim.forward()
        print('IK',local(pad()),Rotation.from_matrix(desired@orient().T).magnitude(), 'joints',d.qpos[qi], 'limits',m.jnt_range[joint_ids].tolist(),flush=True)
        controller.update_initial_joints(d.qpos[qi].copy())
        controller.reset_goal()
        # Install the known initial block pose after staging, then let it settle freely.
        init_pos=origin+frame@np.array([0,setup(SEED)[2],.0151])
        init_q=Rotation.from_matrix(frame@Rotation.from_euler('z',setup(SEED)[1]).as_matrix()).as_quat()[[3,0,1,2]]
        d.set_joint_qpos('pushjoint',np.r_[init_pos,init_q])
        d.set_joint_qvel('pushjoint',np.zeros(6))
        e.sim.forward()
        # Settle the robot and object under the normal physical controller.
        for offset,n in [([-.070,0,.022],25)]:
            for _ in range(n):
                goal=d.site_xpos[site]+origin+frame@offset-pad()
                sim.step(pose_command(goal,desired,d.site_xpos[site],orient(),controller.origin_ori,1.))
        print('CONTACTS',[(m.geom_id2name(c.geom1),m.geom_id2name(c.geom2)) for c in d.contact[:d.ncon] if any(any(tag in (m.geom_id2name(g) or '') for tag in ('gripper','robot0','pushbox')) for g in (c.geom1,c.geom2))][:50],flush=True)
        print('STAGE',local(pad()),local(d.geom_xpos[box]),'surface',origin,'counter',e.worktop.name,flush=True)
        calibration=get_camera_transform_matrix(e.sim,CAM,224,224).copy()
        def snapshot(t):
            obs=sim.observe()
            for c in CAMERAS: assert obs[c+'_image'].shape==(224,224,3)
            image=obs[CAM+'_image'][::-1].copy()
            proj=calibration
            found=detect(image,proj,origin,frame)
            actual=np.array([local(d.geom_xpos[m.geom_name2id(n)])[:2] for n in ('magenta','cyan')])
            np.savez_compressed(OUT/f'obs{t}.npz',**{k:v for k,v in obs.items() if k in (c+'_image' for c in CAMERAS) or k in ('robot0_eef_pos','robot0_eef_quat','robot0_gripper_qpos')},projection=proj)
            print('VIEW',t,[None if x is None else x.tolist() for x in found],actual.tolist(),flush=True)
            return dict(found=[None if x is None else x.tolist() for x in found],truth=actual.tolist(),
                        observation_hashes={k:jhash(obs[k]) for k in sorted(obs) if k in (c+'_image' for c in CAMERAS) or k in ('robot0_eef_pos','robot0_eef_quat','robot0_gripper_qpos')},
                        physics=jhash(np.r_[d.qpos.copy(),d.qvel.copy(),d.ctrl.copy(),d.qacc_warmstart.copy()]))
        initial=snapshot(0)
        (OUT/'calibration.json').write_text(json.dumps(dict(origin=origin.tolist(),frame=frame.tolist())))
        (OUT/'setup.json').write_text(json.dumps(dict(initial=initial,pad=local(pad()).tolist(),origin=origin.tolist(),frame=frame.tolist())))
        assert np.linalg.norm(local(pad())-[-.070,0,.022])<.009,'unreached initial hand pose'
        assert np.linalg.norm(local(d.geom_xpos[box])[:2]-[0,setup(SEED)[2]])<.003,'block moved during staging'
        assert all(not (box in (c.geom1,c.geom2) and any('gripper' in (m.geom_id2name(g) or '') for g in (c.geom1,c.geom2))) for c in d.contact[:d.ncon]), 'hand already touching'
        # The plan compiler sees only observed landmarks and calibrated workspace/hand geometry.
        if all(x is not None for x in initial['found'][:2]):
            marks=np.array(initial['found'][:2]);center=marks.mean(axis=0);axis=marks[1]-marks[0];axis/=np.linalg.norm(axis)
        else:
            center=np.zeros(2);axis=np.array([1.,0.])
        sign=1 if SIDE=='left' else -1
        rear=center-.030*axis+sign*.010*np.array([-axis[1],axis[0]])
        target=np.r_[rear-[.014,0],.022]
        basis=controller.origin_ori.copy().T@frame
        gain=.0125
        def action(local_step):
            return np.r_[np.clip(basis@local_step/gain,-.75,.75),np.zeros(3),1.]
        align=action((target-local(pad()))/8)
        commands=np.array([align]*8+[action([.040/24,0,0])]*24+[action([.115/48,0,0])]*48+
                          [action([0,0,.04/8])]*8+[action([0,0,0])]*8)
        if REP:
            saved_commands=np.load(OUT.parent/f'{SEED}-{SIDE}-0'/'commands.npy')
            np.testing.assert_array_equal(commands,saved_commands)
            commands=saved_commands
        np.save(OUT/'commands.npy',commands)
        # Capture contacts after mj_step1 and before advancing every physics substep.
        native=e._pre_action
        events=[]; trace=[];corners=np.array([[i*.030,j*.018,k*.015] for i in (-1,1) for j in (-1,1) for k in (-1,1)])
        def geometry():
            return local(d.geom_xpos[box]+corners@d.geom_xmat[box].reshape(3,3).T)
        def monitor(*args,**kwargs):
            contacts=[(c.geom1,c.geom2) for c in d.contact[:d.ncon] if box in (c.geom1,c.geom2)]
            hit=any(post in pair for pair in contacts)
            push=any(any('finger' in (m.geom_id2name(g) or '') for g in pair) for pair in contacts)
            xyz=geometry()
            on=(xyz[:,0].min()>-.205 and xyz[:,0].max()<e.worktop.size[1]-.205 and
                np.abs(xyz[:,1]).max()<e.worktop.size[0]/2 and xyz[:,2].min()>-.005)
            events.append((hit,push,on))
            return native(*args,**kwargs)
        e._pre_action=monitor
        for t,a in enumerate(commands,1):
            ret=sim.step(a)
            np.testing.assert_array_equal(ret['actual_action'][:7],a)
            trace.append(dict(t=t,block=local(d.geom_xpos[box]).tolist(),pad=local(pad()).tolist(),
                              min_x=float(geometry()[:,0].min()),hit=any(r[0] for r in events),
                              push=any(r[1] for r in events),on=all(r[2] for r in events),substeps=len(events)))
            assert events
            events.clear()
            if t==32: endpoint=snapshot(t)
        final=snapshot(96)
        success=bool(all(r['on'] and not r['hit'] for r in trace) and trace[-1]['min_x']>.105 and abs(trace[-1]['block'][1])<.075)
        result=dict(seed=SEED,side=SIDE,repeat=REP,initial=initial,endpoint=endpoint,final=final,success=success,
                    first_touch=next((r['t'] for r in trace if r['push']),None),first_hit=next((r['t'] for r in trace if r['hit']),None),
                    trace=trace,origin=origin.tolist(),frame=frame.tolist(),post=[.09,setup(SEED)[0]],command_sha=jhash(commands),tail_sha=jhash(commands[32:]))
        (OUT/'result.json').write_text(json.dumps(result,allow_nan=False))
        print('END',success,result['first_touch'],result['first_hit'],trace[-1],flush=True)
    finally:
        sim.close()

if __name__=='__main__':
    main()
