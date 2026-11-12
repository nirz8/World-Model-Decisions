"""One short robot-only calibration or exact-command replay; no model calls."""
import argparse
import gzip
import json
from pathlib import Path
import time
import numpy as np
from wmd.assets import sha256_file
from wmd.adapters.robocasa import RoboCasaSimulator
from wmd.candidate_bundle import read_candidate
from wmd.coffee_qualification import INSTRUCTION
from wmd.comparison import admit_start
from wmd.grasp_approaches import validate_prefix
from wmd.observation_bundle import IMAGES, KEYS, read_bundle, write_bundle
from wmd.pilot_exchange import publish
from wmd.pilot_rules import without_images
from wmd.pilot_snapshot import snapshot
from wmd.recovery_calibration import ORIGINS, PLANS, require_protocol, recovery_command

INPUT, OUT = Path('/calibration'), Path('/outputs')


def run(origin, plan, repeat, record_only=False):
    cfg=json.loads((INPUT/'protocol.json').read_text());require_protocol(cfg)
    prefix=json.loads((INPUT/'prefixes'/f'origin{origin}.json').read_text())
    prefix_actions=validate_prefix(prefix,origin)
    pack=json.loads((INPUT/'pack.json').read_text());case=next(x for x in pack['cases'] if x['origin']==origin)
    baseline,bm=read_candidate(INPUT/'candidates'/case['candidate'],prefix['decision_input_digest'])
    assert bm['input_digest']==prefix['decision_input_digest']
    replay=None
    if record_only:assert (origin,plan,repeat)==(218,'base_hold',1) and cfg.get('frame_setup_amendment')==2
    if repeat and not record_only:
        manifest=json.loads(Path('/recorded/manifest.json').read_text())
        assert manifest['origin']==origin and manifest['plan']==plan and manifest['repeat']==0
        assert sha256_file('/recorded/commands.npz')==manifest['commands_sha256']
        with np.load('/recorded/commands.npz',allow_pickle=False) as z:replay=z['actions'].copy()
        assert replay.shape==(manifest['command_count'],7) and 0<len(replay)<=64 and np.isfinite(replay).all()
    sim=RoboCasaSimulator(task='CoffeeSetupMug');started=time.monotonic()
    report={'origin':origin,'plan':plan,'repeat':repeat,'status':'running','full_task_outcome':None,
            'native_success_observed':False,'actions_executed':0,'references':{},'observations':{},
            'calibration_complete':False,'recording_or_replay':'exact_open_loop_replay' if repeat and not record_only else 'record',
            'unpaired_due_preserved_setup_failure':record_only,
            'command_input_whitelist':['robot0_eef_pos','initial_and_current_robot_controller_origin_rotation'],
            'model_calls':0,'reference_storage_bytes':0}
    count=0;success=False;commands=[];rotation=None;anchor=None

    def task_row():
        e=sim.env;obs=sim.observe();obj=e.sim.data.body_xpos[e.obj_body_id['obj']].copy()
        return {'episode_action_index':count,'eef_position':obs['robot0_eef_pos'].tolist(),
                'gripper_qpos':obs['robot0_gripper_qpos'].tolist(),'object_position':obj.tolist(),
                'object_quaternion_wxyz':e.sim.data.body_xquat[e.obj_body_id['obj']].tolist(),
                'both_finger_contact_proxy':bool(e._check_grasp(e.robots[0].gripper['right'],e.objects['obj'])),
                'native_success':bool(e._check_success())}

    def observe():
        obs=sim.observe();dest=OUT/'observations'/str(count)
        m=write_bundle(dest,{k:obs[k] for k in KEYS},INSTRUCTION,
                       {'task':sim.task,'layout':1,'style':1,'seed':origin,'boundary':f'after{count}','settling_steps':10})
        report['observations'][str(count)]={'folder':str(dest.relative_to(OUT)),'manifest':m}

    def capture(name):
        dest=OUT/name;dest.mkdir();s=snapshot(sim,dest)
        publish(dest/'initial-nonimage-state.json',without_images(s))
        original=dest/'initial-private-state.json';zipped=original.with_suffix('.json.gz')
        raw_hash,size=sha256_file(original),original.stat().st_size
        with original.open('rb') as src,zipped.open('xb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',compresslevel=1,mtime=0) as dst:
            import shutil
            shutil.copyfileobj(src,dst)
        original.unlink()
        files={p.name:{'sha256':sha256_file(p),'bytes':p.stat().st_size} for p in dest.iterdir()}
        files[zipped.name].update(uncompressed_sha256=raw_hash,uncompressed_bytes=size)
        report['reference_storage_bytes']+=sum(x['bytes'] for x in files.values())
        assert report['reference_storage_bytes']<=cfg['reference_storage_maximum_bytes']//24
        report['references'][name]={'episode_action_index':count,'files':files}

    def image_delta(reference):
        old,_=read_bundle(INPUT/'observations'/reference);obs=sim.observe()
        delta={k:np.abs(obs[k].astype(np.int16)-old[k].astype(np.int16)) for k in IMAGES}
        return {'max_abs':max(int(x.max()) for x in delta.values()),
                'changed_channels':sum(int(np.count_nonzero(x)) for x in delta.values()),
                'proprio_exact':all(np.array_equal(obs[k],old[k]) for k in KEYS if k not in IMAGES),
                'views_distinct':all(not np.array_equal(obs[a],obs[b]) for i,a in enumerate(IMAGES) for b in IMAGES[i+1:])}

    def admission(name,reference_name,observation_name):
        def state(path):
            with gzip.open(path/'initial-private-state.json.gz','rt') as f:private=json.load(f)
            return private,json.loads((path/'initial-physics.json').read_text())
        check=admit_start(*state(INPUT/'references'/f'origin{origin}'/reference_name),
                          *state(OUT/name),image_delta(observation_name),cfg)
        report.setdefault('admissions',{})[name]=check
        assert check['development_admitted'],'Calibration replay admission failed'

    try:
        sim.reset(origin)
        assert sim.env.control_freq==20 and sim.env.action_dim==12 and sim.env.get_ep_meta()['lang']==INSTRUCTION
        report.update(initial_time=float(sim.env.sim.data.time),initial_step=int(sim.env.timestep))
        observe();capture('initial');admission('initial','initial',prefix['initial_observation'])
        with (OUT/'steps.jsonl').open('x') as steps,(OUT/'task-trace.jsonl').open('x') as task:
            task.write(json.dumps(task_row(),allow_nan=False)+'\n');task.flush()
            def execute(action,kind,phase=None,target=None):
                nonlocal count,success
                assert not success
                frame_before=None if kind=='prefix' else np.asarray(sim.env.robots[0].part_controllers['right'].origin_ori).copy().tolist()
                result=sim.step(action);count+=1;success=bool(result['success'])
                assert result['actual_action']==list(map(float,action))+[0.,0.,0.,0.,-1.]
                row={k:result[k] for k in ('actual_action','step','sim_time','reward','done','success')}
                row.update(episode_action_index=count,command_kind=kind,phase=phase,
                           command_origin_rotation=frame_before,
                           target_world=None if target is None else np.asarray(target).tolist())
                steps.write(json.dumps(row,allow_nan=False)+'\n');steps.flush()
                task.write(json.dumps(task_row(),allow_nan=False)+'\n');task.flush()
                if result['done'] and not success:raise RuntimeError('Unexpected native termination')
            for action in prefix_actions:
                execute(action,'prefix')
                if success:raise RuntimeError('Saved96 prefix unexpectedly terminates')
            observe();capture('decision');admission('decision','decision',prefix['decision_observation'])
            controller=sim.env.robots[0].part_controllers['right']
            assert controller.input_ref_frame=='base' and controller.input_type=='delta' and controller._goal_update_mode=='achieved'
            assert np.array_equal(np.asarray(controller.output_max),np.array([.05,.05,.05,.5,.5,.5]))
            rotation=np.asarray(controller.origin_ori).copy();anchor=sim.observe()['robot0_eef_pos'].copy()
            assert np.allclose(rotation.T@rotation,np.eye(3),rtol=0,atol=1e-10)
            assert np.allclose(rotation[:,2],[0,0,1],rtol=0,atol=1e-10)
            report.update(anchor_world=anchor.tolist(),robot_origin_rotation=rotation.tolist(),
                          controller_frame='base',controller_goal_update_mode='achieved')
            for i in range(64 if replay is None else len(replay)):
                obs=sim.observe();assert np.linalg.norm(obs['robot0_eef_pos']-anchor)<.15
                current_rotation=np.asarray(controller.origin_ori).copy()
                assert np.allclose(current_rotation.T@current_rotation,np.eye(3),rtol=0,atol=1e-10)
                if replay is not None:
                    action=replay[i];phase='replay';target=None
                elif plan=='base_hold':
                    action=baseline['actions'][i] if i<32 else np.r_[np.zeros(6),baseline['actions'][-1,6]]
                    phase='original32' if i<32 else 'hold';target=None
                else:
                    action,phase,target=recovery_command(i,plan,anchor,obs['robot0_eef_pos'],rotation,current_rotation)
                commands.append(np.asarray(action,dtype=np.float64).copy());execute(action,'calibration',phase,target)
                if i+1 in (4,16,28,32,44,52,64):observe()
                if i==31:
                    capture('after32')
                    if plan=='base_hold':admission('after32','baseline128',case['baseline128_observation'])
                if success:break
            capture('terminal')
            if str(count) not in report['observations']:observe()
            report.update(status='completed',calibration_complete=len(commands)==64)
    except BaseException as exc:
        report.update(status='incomplete',error=repr(exc));raise
    finally:
        if commands:np.savez_compressed(OUT/'commands.npz',actions=np.asarray(commands,dtype=np.float64))
        report.update(actions_executed=count,native_success_observed=success,seconds=time.monotonic()-started)
        sim.close();publish(OUT/'episode.json',report)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--origin',type=int,choices=ORIGINS,required=True)
    p.add_argument('--plan',choices=PLANS,required=True);p.add_argument('--repeat',type=int,choices=[0,1],required=True)
    p.add_argument('--record-only',action='store_true')
    a=p.parse_args();run(a.origin,a.plan,a.repeat,a.record_only)
