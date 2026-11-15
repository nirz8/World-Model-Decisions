"""Exact384 reconstruction and fixed32 choice; common proprioceptive continuation policy."""
import argparse,gzip,json,time
from pathlib import Path
import numpy as np
from wmd.assets import sha256_file
from wmd.adapters.robocasa import RoboCasaSimulator
from wmd.coffee_qualification import INSTRUCTION
from wmd.comparison import admit_start
from wmd.observation_bundle import IMAGES,KEYS,read_bundle,write_bundle
from wmd.pilot_exchange import publish
from wmd.pilot_rules import without_images
from wmd.pilot_snapshot import snapshot
from wmd.mug_release_opportunity import ORIGINS,GRASPS,PLANS,case_id
from wmd.mug_release_servo import require_protocol,withdraw_goal
from wmd.targeted_grasp import pose_command
INPUT,OUT=Path('/calibration'),Path('/outputs')
def read(p):return json.loads(Path(p).read_text())
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')
def run(origin,grasp,plan,repeat):
    cfg=read(INPUT/'protocol.json');require_protocol(cfg);cid=case_id(origin,grasp);folder=INPUT/'cases'/cid;manifest=read(folder/'manifest.json')
    arrays={}
    for name,shape in [('prefix',(384,7))]:
        path=folder/(name+'.npz');assert sha256_file(path)==manifest[name+'_sha256']
        with np.load(path,allow_pickle=False) as z:arrays[name]=z['actions'].copy()
        assert arrays[name].shape==shape and np.isfinite(arrays[name]).all()
    decision_file=folder/('decision-'+plan+'.npz');assert sha256_file(decision_file)==manifest['decision_sha256'][plan]
    with np.load(decision_file,allow_pickle=False) as z:decision=z['actions'].copy()
    assert decision.shape==(32,7) and np.isfinite(decision).all()
    sim=RoboCasaSimulator(task='CoffeeSetupMug');started=time.monotonic();count=0;success=False
    report={'origin':origin,'grasp':grasp,'plan':plan,'repeat':repeat,'status':'running','success':None,'completed':False,
            'decision_sha256':manifest['decision_sha256'][plan],'actions_executed':0,'references':{},'observations':{},'admissions':{},'model_calls':0,
            'reference_storage_bytes':0,'nominal416_available':False,'continuation':'robot_proprioceptive_pose_servo'}
    def task_row():
        from robocasa.utils import object_utils as OU
        e=sim.env;site=e.robots[0].eef_site_id['right'];obj=e.sim.data.body_xpos[e.obj_body_id['obj']].copy();hand=e.sim.data.site_xpos[site].copy()
        target=e.sim.data.site_xpos[e.sim.model.site_name2id(e.coffee_machine.naming_prefix+'receptacle_place_site')].copy()
        return {'episode_action_index':count,'object_position':obj.tolist(),'object_quaternion_wxyz':e.sim.data.body_xquat[e.obj_body_id['obj']].tolist(),
                'gripper_site_position':hand.tolist(),'eef_site_rotation':e.sim.data.site_xmat[site].reshape(3,3).copy().tolist(),
                'controller_origin_rotation':e.robots[0].part_controllers['right'].origin_ori.copy().tolist(),
                'target_site_position':target.tolist(),'target_xy_distance':float(np.linalg.norm(obj[:2]-target[:2])),
                'target_abs_z_distance':float(abs(obj[2]-target[2])),'gripper_object_distance':float(np.linalg.norm(obj-hand)),
                'gripper_qpos':sim.observe()['robot0_gripper_qpos'].tolist(),'gripper_current_action':e.robots[0].gripper['right'].current_action.tolist(),
                'both_finger_contact_proxy':bool(e._check_grasp(e.robots[0].gripper['right'],e.objects['obj'])),
                'counter_contact':bool(OU.check_obj_fixture_contact(e,'obj',e.counter)),
                'coffee_machine_contact':bool(OU.check_obj_fixture_contact(e,'obj',e.coffee_machine)),'native_success':bool(e._check_success())}
    def observe():
        key=str(count)
        if key in report['observations']:return
        obs=sim.observe();dest=OUT/'observations'/key
        m=write_bundle(dest,{k:obs[k] for k in KEYS},INSTRUCTION,{'task':sim.task,'layout':1,'style':1,'seed':origin,'boundary':'initial' if count==0 else f'after{count}','settling_steps':10})
        report['observations'][key]={'folder':str(dest.relative_to(OUT)),'manifest':m}
    def capture():
        key=str(count);observe()
        if key in report['references']:return
        dest=OUT/'states'/key;dest.mkdir(parents=True);s=snapshot(sim,dest);publish(dest/'initial-nonimage-state.json',without_images(s))
        original=dest/'initial-private-state.json';zipped=original.with_suffix('.json.gz');raw_hash,size=sha256_file(original),original.stat().st_size
        with original.open('rb') as src,zipped.open('xb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',compresslevel=1,mtime=0) as dst:
            import shutil;shutil.copyfileobj(src,dst)
        original.unlink();files={p.name:{'sha256':sha256_file(p),'bytes':p.stat().st_size} for p in dest.iterdir()}
        files[zipped.name].update(uncompressed_sha256=raw_hash,uncompressed_bytes=size);report['reference_storage_bytes']+=sum(x['bytes'] for x in files.values())
        assert report['reference_storage_bytes']<=cfg['reference_storage_maximum_bytes']//26;report['references'][key]={'folder':str(dest.relative_to(OUT)),'files':files}
    def admit():
        old,_=read_bundle(folder/'references'/str(count)/'observation');obs=sim.observe();d={k:np.abs(obs[k].astype(np.int16)-old[k].astype(np.int16)) for k in IMAGES}
        delta={'max_abs':max(int(v.max()) for v in d.values()),'changed_channels':sum(int(np.count_nonzero(v)) for v in d.values()),
               'proprio_exact':all(np.array_equal(obs[k],old[k]) for k in KEYS if k not in IMAGES),
               'views_distinct':all(not np.array_equal(obs[a],obs[b]) for i,a in enumerate(IMAGES) for b in IMAGES[i+1:])}
        a=admit_start(*state(folder/'references'/str(count)/'state'),*state(OUT/'states'/str(count)),delta,cfg);report['admissions'][str(count)]=a;assert a['development_admitted']
    try:
        sim.reset(origin);e=sim.env;assert e.control_freq==20 and e.action_dim==12 and e.get_ep_meta()['lang']==INSTRUCTION
        report.update(initial_time=float(e.sim.data.time),initial_step=int(e.timestep));capture();admit()
        with (OUT/'steps.jsonl').open('x') as steps,(OUT/'task-trace.jsonl').open('x') as task:
            task.write(json.dumps(task_row(),allow_nan=False)+'\n');task.flush()
            def execute(action,kind,target=None):
                nonlocal count,success
                assert not success;result=sim.step(action);count+=1;success=bool(result['success'])
                assert result['actual_action']==list(map(float,action))+[0.,0.,0.,0.,-1.]
                row={k:result[k] for k in ('actual_action','step','sim_time','reward','done','success')};row.update(episode_action_index=count,command_kind=kind,target_world=target)
                steps.write(json.dumps(row,allow_nan=False)+'\n');steps.flush();task.write(json.dumps(task_row(),allow_nan=False)+'\n');task.flush()
                if result['done'] and not success:raise RuntimeError('Unexpected native termination')
                if count>384 and ((count<=448 and count%4==0) or (count>448 and count%16==0)):observe()
                if count==400:capture()
            for action in arrays['prefix']:
                execute(action,'prefix')
                if success:raise RuntimeError('Reference prefix unexpectedly succeeds before choice')
                if count in (96,192,384):capture();admit()
            controller=e.robots[0].part_controllers['right'];assert controller.input_ref_frame=='base' and controller.input_type=='delta' and controller._goal_update_mode=='achieved'
            assert np.array_equal(np.asarray(controller.output_max),[.05,.05,.05,.5,.5,.5])
            for action in decision:
                execute(action,'decision')
                if success:break
            if count==416:capture();report['nominal416_available']=True
            if not success:
                row416=task_row();anchor=row416['gripper_site_position'];orientation=row416['eef_site_rotation']
                report['continuation_anchor']={'position':anchor,'orientation':orientation,'outward':manifest['outward']}
                for relative in range(184):
                    if success:break
                    goal=withdraw_goal(anchor,manifest['outward'],relative)
                    now=task_row()
                    action=pose_command(goal,orientation,now['gripper_site_position'],now['eef_site_rotation'],controller.origin_ori,0.)
                    action[:6]=np.clip(action[:6],-.3,.3)
                    execute(action,'shared_servo_policy',target=goal)
                    if count%32==0:observe()
            capture();assert success or count==600;report.update(status='completed',completed=True,success=success)
    except BaseException as exc:report.update(status='incomplete',error=repr(exc));raise
    finally:
        report.update(actions_executed=count,native_success_observed=success,seconds=time.monotonic()-started);sim.close();publish(OUT/'episode.json',report)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--origin',type=int,choices=ORIGINS,required=True);p.add_argument('--grasp',choices=GRASPS,required=True);p.add_argument('--plan',choices=PLANS,required=True);p.add_argument('--repeat',type=int,choices=(0,1),required=True);a=p.parse_args();run(a.origin,a.grasp,a.plan,a.repeat)
