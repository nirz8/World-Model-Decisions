"""One bounded full-task placement repair or exact command replay."""
import argparse
import gzip
import json
from pathlib import Path
import time
import numpy as np
from wmd.assets import sha256_file
from wmd.adapters.robocasa import RoboCasaSimulator
from wmd.coffee_qualification import INSTRUCTION
from wmd.comparison import admit_start
from wmd.grasp_approaches import validate_prefix
from wmd.observation_bundle import IMAGES, KEYS, read_bundle, write_bundle
from wmd.pilot_exchange import publish
from wmd.pilot_rules import without_images
from wmd.pilot_snapshot import snapshot
from wmd.placement_repair import ORIGINS, PLANS, Controller, geometry, require_protocol
from wmd.targeted_grasp import pose_command

INPUT, OUT = Path('/calibration'), Path('/outputs')
def read(p):return json.loads(Path(p).read_text())
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')


def run(origin, plan, repeat):
    cfg=read(INPUT/'protocol.json');require_protocol(cfg)
    prefix=read(INPUT/'prefixes'/f'origin{origin}.json');prefix_actions=validate_prefix(prefix,origin)
    grasp_dir=INPUT/'recorded'/f'e{origin}-{plan}';gm=read(grasp_dir/'manifest.json')
    assert gm['origin']==origin and gm['plan']==plan and gm['command_count']==96
    assert sha256_file(grasp_dir/'commands.npz')==gm['commands_sha256']
    with np.load(grasp_dir/'commands.npz',allow_pickle=False) as z:grasp=z['actions'].copy()
    assert grasp.shape==(96,7) and np.isfinite(grasp).all()
    replay=None
    if repeat:
        m=read(Path('/recorded/manifest.json'))
        assert (m['origin'],m['plan'])==(origin,plan) and sha256_file('/recorded/commands.npz')==m['commands_sha256']
        with np.load('/recorded/commands.npz',allow_pickle=False) as z:replay=z['actions'].copy()
        assert replay.shape==(m['command_count'],7) and 0<len(replay)<=408
    sim=RoboCasaSimulator(task='CoffeeSetupMug');started=time.monotonic();count=0;success=False;commands=[];control=None
    report={'origin':origin,'plan':plan,'repeat':repeat,'status':'running','success':None,'completed':False,
            'actions_executed':0,'references':{},'observations':{},'admissions':{},'model_calls':0,
            'privileged_geometry_proposer':True,'reference_storage_bytes':0}

    def task_row():
        from robocasa.utils import object_utils as OU
        e=sim.env;site=e.robots[0].eef_site_id['right'];obj=e.sim.data.body_xpos[e.obj_body_id['obj']].copy()
        hand=e.sim.data.site_xpos[site].copy();target=e.sim.data.site_xpos[e.sim.model.site_name2id(e.coffee_machine.naming_prefix+'receptacle_place_site')].copy()
        return {'episode_action_index':count,'object_position':obj.tolist(),
                'object_quaternion_wxyz':e.sim.data.body_xquat[e.obj_body_id['obj']].tolist(),
                'eef_site_rotation':e.sim.data.site_xmat[site].reshape(3,3).copy().tolist(),
                'gripper_site_position':hand.tolist(),'target_site_position':target.tolist(),
                'target_xy_distance':float(np.linalg.norm(obj[:2]-target[:2])),
                'target_abs_z_distance':float(abs(obj[2]-target[2])),
                'gripper_object_distance':float(np.linalg.norm(obj-hand)),
                'gripper_qpos':sim.observe()['robot0_gripper_qpos'].tolist(),
                'both_finger_contact_proxy':bool(e._check_grasp(e.robots[0].gripper['right'],e.objects['obj'])),
                'counter_contact':bool(OU.check_obj_fixture_contact(e,'obj',e.counter)),
                'coffee_machine_contact':bool(OU.check_obj_fixture_contact(e,'obj',e.coffee_machine)),
                'native_success':bool(e._check_success())}

    def capture():
        key=str(count)
        if key in report['references']:return
        obs=sim.observe();dest=OUT/'observations'/key
        m=write_bundle(dest,{k:obs[k] for k in KEYS},INSTRUCTION,
                       {'task':sim.task,'layout':1,'style':1,'seed':origin,'boundary':'initial' if count==0 else f'after{count}','settling_steps':10})
        report['observations'][key]={'folder':str(dest.relative_to(OUT)),'manifest':m}
        dest=OUT/'states'/key;dest.mkdir(parents=True);s=snapshot(sim,dest)
        publish(dest/'initial-nonimage-state.json',without_images(s))
        original=dest/'initial-private-state.json';zipped=original.with_suffix('.json.gz')
        raw_hash,size=sha256_file(original),original.stat().st_size
        with original.open('rb') as src,zipped.open('xb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',compresslevel=1,mtime=0) as dst:
            import shutil
            shutil.copyfileobj(src,dst)
        original.unlink();files={p.name:{'sha256':sha256_file(p),'bytes':p.stat().st_size} for p in dest.iterdir()}
        files[zipped.name].update(uncompressed_sha256=raw_hash,uncompressed_bytes=size)
        report['reference_storage_bytes']+=sum(x['bytes'] for x in files.values())
        assert report['reference_storage_bytes']<=cfg['reference_storage_maximum_bytes']//16
        report['references'][key]={'folder':str(dest.relative_to(OUT)),'files':files}

    def admit(count,reference,obsname):
        old,_=read_bundle(INPUT/'observations'/obsname);obs=sim.observe()
        d={k:np.abs(obs[k].astype(np.int16)-old[k].astype(np.int16)) for k in IMAGES}
        delta={'max_abs':max(int(v.max()) for v in d.values()),'changed_channels':sum(int(np.count_nonzero(v)) for v in d.values()),
               'proprio_exact':all(np.array_equal(obs[k],old[k]) for k in KEYS if k not in IMAGES),
               'views_distinct':all(not np.array_equal(obs[a],obs[b]) for i,a in enumerate(IMAGES) for b in IMAGES[i+1:])}
        check=admit_start(*state(reference),*state(OUT/'states'/str(count)),delta,cfg)
        report['admissions'][str(count)]=check;assert check['development_admitted'],'Replay admission failed'

    try:
        sim.reset(origin);e=sim.env
        assert e.control_freq==20 and e.action_dim==12 and e.get_ep_meta()['lang']==INSTRUCTION
        report.update(initial_time=float(e.sim.data.time),initial_step=int(e.timestep))
        capture();admit(0,INPUT/'references'/f'origin{origin}'/'initial',prefix['initial_observation'])
        with (OUT/'steps.jsonl').open('x') as steps,(OUT/'task-trace.jsonl').open('x') as task:
            task.write(json.dumps(task_row(),allow_nan=False)+'\n');task.flush()
            def execute(action,kind,phase=None,target=None):
                nonlocal count,success
                assert not success
                frame=None if kind!='placement' else np.asarray(e.robots[0].part_controllers['right'].origin_ori).copy().tolist()
                result=sim.step(action);count+=1;success=bool(result['success'])
                assert result['actual_action']==list(map(float,action))+[0.,0.,0.,0.,-1.]
                row={k:result[k] for k in ('actual_action','step','sim_time','reward','done','success')}
                row.update(episode_action_index=count,command_kind=kind,phase=phase,target_world=target,command_origin_rotation=frame)
                steps.write(json.dumps(row,allow_nan=False)+'\n');steps.flush();task.write(json.dumps(task_row(),allow_nan=False)+'\n');task.flush()
                if result['done'] and not success:raise RuntimeError('Unexpected native termination')
            for action in prefix_actions:execute(action,'prefix')
            assert not success and count==96
            capture();admit(96,INPUT/'references'/f'origin{origin}'/'decision',prefix['decision_observation'])
            for action in grasp:execute(action,'grasp')
            assert not success and count==192
            endpoint=read(INPUT/'endpoints'/f'e{origin}-{plan}'/'endpoint.json')
            capture();admit(192,INPUT/'endpoints'/f'e{origin}-{plan}'/'state',endpoint['observation'])
            controller=e.robots[0].part_controllers['right']
            assert controller.input_ref_frame=='base' and controller.input_type=='delta' and controller._goal_update_mode=='achieved'
            assert np.array_equal(np.asarray(controller.output_max),[.05,.05,.05,.5,.5,.5])
            t=task_row();frozen=geometry(t['object_position'],t['target_site_position'],e.objects['obj'].bottom_offset)
            report.update(frozen_geometry=frozen,initial_eef_site_rotation=t['eef_site_rotation'],object_bottom_offset=e.objects['obj'].bottom_offset.tolist())
            control=Controller(frozen,t['eef_site_rotation'])
            for i in range(408 if replay is None else len(replay)):
                t=task_row();goal,grip,phase=control.target(i,t['object_position'],t['gripper_site_position'])
                proposed=pose_command(goal,control.orientation,t['gripper_site_position'],t['eef_site_rotation'],controller.origin_ori,grip)
                proposed[:6]=np.clip(proposed[:6],-.3,.3)
                action=proposed if replay is None else replay[i]
                if control.release_index==i:capture()
                commands.append(np.asarray(action,dtype=np.float64).copy());execute(action,'placement',phase,goal)
                if count%32==0 or success:capture()
                if success:break
            capture();assert success or count==600
            report.update(status='completed',success=success,completed=True)
    except BaseException as exc:
        report.update(status='incomplete',error=repr(exc));raise
    finally:
        if commands:np.savez_compressed(OUT/'commands.npz',actions=np.asarray(commands,dtype=np.float64))
        report.update(actions_executed=count,release_relative_index=None if control is None else control.release_index,
                      release_position=None if control is None else control.release_position,seconds=time.monotonic()-started)
        sim.close();publish(OUT/'episode.json',report)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--origin',type=int,choices=ORIGINS,required=True);p.add_argument('--plan',choices=PLANS,required=True)
    p.add_argument('--repeat',type=int,choices=[0,1],required=True);a=p.parse_args();run(a.origin,a.plan,a.repeat)
