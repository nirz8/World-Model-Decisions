"""One new scripted prefix or a matched release branch; zero model calls."""
import argparse,gzip,json,time
from pathlib import Path
import numpy as np
from wmd.assets import sha256_file
from wmd.adapters.robocasa import RoboCasaSimulator
from wmd.coffee_qualification import INSTRUCTION
from wmd.comparison import admit_start
from wmd.observation_bundle import IMAGES,KEYS,read_bundle,write_bundle
from wmd.pilot_exchange import publish,receive
from wmd.candidate_bundle import read_candidate
from wmd.pilot_rules import without_images
from wmd.pilot_snapshot import snapshot
from wmd.targeted_grasp import compiled_vertices,geometry_targets,world_grasp,pose_command,phase
from wmd.placement_repair import geometry,Controller
from wmd.mug_release_servo import withdraw_goal
from wmd.mug_release_native_reach import ORIGINS,PLANS,case,require_protocol,decision_delta,held_precondition
EXCHANGE=Path('/exchange')
INPUT,OUT,PREFIX,RECORDED=Path('/calibration'),Path('/outputs'),Path('/prefixes'),Path('/recorded')
def read(p):return json.loads(p.read_text())
def private(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')

def run(origin,stage,plan,repeat):
    cfg=read(INPUT/'protocol.json');require_protocol(cfg);spec=case(cfg,origin);inputs=read(INPUT/'manifest.json')
    assert all(sha256_file(INPUT/n)==h for n,h in inputs['sha256'].items())
    sim=RoboCasaSimulator(task='CoffeeSetupMug');started=time.monotonic();count=0;success=False;rows=[];commands=[]
    report={'origin':origin,'stage':stage,'plan':plan,'repeat':repeat,'case':spec,'status':'running','completed':False,
        'success':None,'actions_executed':0,'references':{},'observations':{},'admissions':{},'model_calls':0,
        'reference_storage_bytes':0,'scripted_privileged_preparation':True,'native_utility_unchanged':True}
    recorded=None
    if repeat:
        old=read(RECORDED/'episode.json');assert old['origin']==origin and old['plan']==plan and old['repeat']==0 and old['completed']
        with np.load(RECORDED/'commands.npz',allow_pickle=False) as z:recorded=z['actions'].copy()
        report['replayed_episode_sha256']=sha256_file(RECORDED/'episode.json');report['replayed_commands_sha256']=sha256_file(RECORDED/'commands.npz')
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
        files[zipped.name].update(uncompressed_sha256=raw_hash,uncompressed_bytes=size)
        report['reference_storage_bytes']+=sum(x['bytes'] for x in files.values());assert report['reference_storage_bytes']<=cfg['reference_storage_maximum_bytes']//34
        report['references'][key]={'folder':str(dest.relative_to(OUT)),'files':files}
    def admit():
        old,_=read_bundle(PREFIX/'observations'/str(count));obs=sim.observe();d={k:np.abs(obs[k].astype(np.int16)-old[k].astype(np.int16)) for k in IMAGES}
        delta={'max_abs':max(int(v.max()) for v in d.values()),'changed_channels':sum(int(np.count_nonzero(v)) for v in d.values()),
            'proprio_exact':all(np.array_equal(obs[k],old[k]) for k in KEYS if k not in IMAGES),
            'views_distinct':all(not np.array_equal(obs[a],obs[b]) for i,a in enumerate(IMAGES) for b in IMAGES[i+1:])}
        a=admit_start(*private(PREFIX/'states'/str(count)),*private(OUT/'states'/str(count)),delta,cfg)
        report['admissions'][str(count)]=a;assert a['development_admitted'],'Prefix reconstruction admission failed'
    try:
        sim.reset(origin);e=sim.env;assert e.control_freq==20 and e.action_dim==12 and e.get_ep_meta()['lang']==INSTRUCTION
        report.update(initial_time=float(e.sim.data.time),initial_step=int(e.timestep));capture()
        controller=e.robots[0].part_controllers['right'];assert controller.input_ref_frame=='base' and controller.input_type=='delta' and controller._goal_update_mode=='achieved'
        assert np.array_equal(np.asarray(controller.output_max),[.05,.05,.05,.5,.5,.5])
        with (OUT/'steps.jsonl').open('x') as steps,(OUT/'task-trace.jsonl').open('x') as task:
            first=task_row();rows.append(first);task.write(json.dumps(first,allow_nan=False)+'\n');task.flush()
            def execute(proposed,kind,target=None,orientation=None):
                nonlocal count,success
                assert not success
                action=np.asarray(proposed,dtype=np.float64) if recorded is None else recorded[count]
                assert action.shape==(7,) and np.isfinite(action).all()
                result=sim.step(action);commands.append(action.copy());count+=1;success=bool(result['success'])
                assert result['actual_action']==list(map(float,action))+[0.,0.,0.,0.,-1.]
                row={k:result[k] for k in ('actual_action','step','sim_time','reward','done','success')}
                row.update(episode_action_index=count,command_kind=kind,target_world=None if target is None else np.asarray(target).tolist(),target_rotation=None if orientation is None else np.asarray(orientation).tolist())
                steps.write(json.dumps(row,allow_nan=False)+'\n');steps.flush();t=task_row();rows.append(t);task.write(json.dumps(t,allow_nan=False)+'\n');task.flush()
                if result['done'] and not success:raise RuntimeError('Unexpected native termination')
                if 320<=count<=448 and count%8==0 or count>448 and count%16==0:observe()
                if count in (400,416,448):capture()
            def servo(goal,orientation,grip,kind):
                t=rows[-1];a=pose_command(goal,orientation,t['gripper_site_position'],t['eef_site_rotation'],controller.origin_ori,grip)
                if kind!='grasp':a[:6]=np.clip(a[:6],-.3,.3)
                execute(a,kind,goal,orientation)
            if stage=='prefix':
                ready=receive(EXCHANGE/'replies/ready.json',timeout=300);assert ready['status']=='ready'
                report['prefix_queries']=[]
                for i in range(6):
                    index=i+1
                    if success:
                        publish(EXCHANGE/'control'/f'{index:06d}.json',{'kind':'skip'})
                        assert receive(EXCHANGE/'replies'/f'{index:06d}.json',timeout=60)['status']=='skipped'
                        continue
                    name=f'e{origin}-c{count:03d}';obs=sim.observe()
                    m=write_bundle(EXCHANGE/'observations'/name,{k:obs[k] for k in KEYS},INSTRUCTION,{'task':sim.task,'layout':1,'style':1,'seed':origin,'boundary':'initial' if count==0 else f'after{count}','settling_steps':10})
                    publish(EXCHANGE/'control'/f'{index:06d}.json',{'kind':'generate','observation':name,'candidate':name,'seed':195,'denoising_steps':5})
                    receipt=receive(EXCHANGE/'replies'/f'{index:06d}.json',timeout=120);assert receipt['status']=='generated'
                    arrays,cm=read_candidate(EXCHANGE/'candidates'/name,m['digest']);assert cm['seed']==195 and cm['digest']==receipt['manifest']['digest']
                    report['prefix_queries'].append({'index':index,'observation':name,'candidate':name,'manifest':cm,'denoising_steps':5})
                    report['model_calls']+=1
                    for action in arrays['actions'][:16]:
                        execute(action,'native_reach')
                        if success:break
                publish(EXCHANGE/'control/000007.json',{'kind':'stop'})
                assert receive(EXCHANGE/'replies/000007.json',timeout=60)['status']=='stopped'
                if not success:
                    capture();assert count==96
                    e=sim.env;site=e.robots[0].eef_site_id['right'];obj_id=e.obj_body_id['obj'];pad=read(INPUT/'geometry.json')['pad']
                    assert sha256_file('/opt/robosuite/robosuite/models/assets/grippers/panda_gripper.xml')==pad['xml_sha256']
                    ids=[e.sim.model.geom_name2id(n) for n in e.objects['obj'].contact_geoms]
                    vertices=compiled_vertices(e.sim.model,e.sim.data,ids,e.sim.data.body_xpos[obj_id],e.sim.data.body_xmat[obj_id].reshape(3,3));targets=geometry_targets(vertices)
                    report['mug_geometry']=targets;anchor=np.asarray(rows[-1]['gripper_site_position']);rotation=np.asarray(rows[-1]['eef_site_rotation'])
                    frozen=None
                    for i in range(96):
                        if i==12:
                            pos=e.sim.data.body_xpos[obj_id].copy();rot=e.sim.data.body_xmat[obj_id].reshape(3,3).copy()
                            goal,orientation,point=world_grasp(targets,spec['grasp'],pos,rot,rows[-1]['eef_site_rotation'],pad['pad_offset_local'])
                            frozen={'position':goal.tolist(),'orientation':orientation.tolist(),'grasp_point':point.tolist()};report['grasp_target']=frozen
                        if i<12:goal=anchor+np.array([0,0,.10]);orientation=rotation
                        else:
                            goal=np.asarray(frozen['position']).copy();orientation=np.asarray(frozen['orientation'])
                            if phase(i)=='align':goal+=np.array([0,0,.10])
                            elif phase(i) in ('lift','hold'):goal+=np.array([0,0,.06])
                        servo(goal,orientation,-1. if i<52 else 1.,'grasp')
                        if success:break
                    if not success:
                        capture();assert count==192;t=rows[-1]
                        frozen_geometry=geometry(t['object_position'],t['target_site_position'],e.objects['obj'].bottom_offset)
                        for k in range(3):frozen_geometry['desired_object_position'][k]+=spec['radial_offset_m']*frozen_geometry['outward'][k]+(spec['height_offset_m'] if k==2 else 0.)
                        report['frozen_geometry']=frozen_geometry;control=Controller(frozen_geometry,t['eef_site_rotation'])
                        for i in range(192):
                            t=rows[-1];goal,grip,_=control.target(i,t['object_position'],t['gripper_site_position']);assert grip==1. and control.release_index is None
                            servo(goal,control.orientation,grip,'carry')
                            if success:break
                capture();report['held_precondition']=held_precondition(rows)
                report.update(status='completed',completed=True,prefix_available=count==384 and not success,success=True if success else None)
            else:
                old=read(PREFIX/'episode.json');assert old['prefix_available'] and old['origin']==origin
                with np.load(PREFIX/'commands.npz',allow_pickle=False) as z:prefix=z['actions'].copy()
                assert prefix.shape==(384,7);report['prefix_commands_sha256']=sha256_file(PREFIX/'commands.npz');admit()
                for action in prefix:
                    execute(action,'prefix')
                    assert not success,'Prefix unexpectedly succeeds'
                    if count in (96,192,384):capture();admit()
                report['held_precondition']=held_precondition(rows);outward=old['frozen_geometry']['outward']
                anchor=np.array(rows[-1]['gripper_site_position']);orientation=np.array(rows[-1]['eef_site_rotation']);goal=anchor+decision_delta(plan,outward)
                report['decision_target']={'anchor':anchor.tolist(),'position':goal.tolist(),'orientation':orientation.tolist(),'outward':outward}
                for i in range(32):
                    servo(goal,orientation,1. if i<16 else -1.,'decision')
                    if success:break
                if count==416:
                    anchor=np.array(rows[-1]['gripper_site_position']);orientation=np.array(rows[-1]['eef_site_rotation']);report['withdraw_anchor']={'position':anchor.tolist(),'orientation':orientation.tolist()}
                    for i in range(184):
                        if success:break
                        servo(withdraw_goal(anchor,outward,i),orientation,0.,'shared_servo_policy')
                capture();assert success or count==600
                if recorded is not None:assert len(commands)==len(recorded)
                report.update(status='completed',completed=True,success=success)
    except BaseException as exc:report.update(status='incomplete',error=repr(exc));raise
    finally:
        if commands:np.savez_compressed(OUT/'commands.npz',actions=np.array(commands,dtype=np.float64))
        report.update(actions_executed=count,native_success_observed=success,seconds=time.monotonic()-started)
        sim.close();publish(OUT/'episode.json',report)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--origin',type=int,choices=ORIGINS,required=True);p.add_argument('--stage',choices=('prefix','branch'),required=True);p.add_argument('--plan',choices=PLANS,default='here');p.add_argument('--repeat',type=int,choices=(0,1),default=0);a=p.parse_args();run(a.origin,a.stage,a.plan,a.repeat)
