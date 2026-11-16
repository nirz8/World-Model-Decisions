"""Independent CPU audit of new prefixes, measured motion and release opportunity."""
import argparse,gzip,json,math,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_qualification import native_predicate,validate_trace,INSTRUCTION
from wmd.comparison import admit_start
from wmd.observation_bundle import IMAGES,KEYS,read_bundle
from wmd.targeted_grasp import pose_command,world_grasp,phase
from wmd.placement_repair import Controller
from wmd.mug_release_varied import ORIGINS,PLANS,decision_delta,geometry_score,held_precondition
from wmd.mug_release_servo import withdraw_goal
from wmd.mug_release_analysis import summarize
from wmd.candidate_bundle import read_candidate

def read(p):return json.loads(p.read_text())
def lines(p):return [json.loads(s) for s in p.read_text().splitlines()]
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')
def audit(cohort):
    native=cohort in ('native_reach','replication');name='mug_release_'+cohort+'_2026-11-16';base=ROOT/'outputs'/name;mirror=base/'mirror';cfg=read(base/'input/protocol.json');freeze=read(base/'freeze.json');closing=read(mirror/'closing.json');tag={'native_reach':'mr04','replication':'mr05','varied':'mr03'}[cohort];origins=tuple(c['origin'] for c in cfg['cases'])
    assert closing['coordinator']['status']=='completed';assert all(x['state']=='succeeded' for x in closing['jobs'].values())
    assert closing['source_hashes_pass'] and closing['input_hashes_pass']
    if native:assert closing['prefix_hashes_pass']
    assert all(sha256_file(base/'source'/n)==h for n,h in freeze['source_sha256'].items());assert all(sha256_file(base/'input'/n)==h for n,h in freeze['input_sha256'].items())
    assert all(sha256_file(ROOT/n)==h for n,h in freeze['prior_evidence_sha256'].items())
    prefixes={};allrows=[];checks={'commands':0,'admissions':0,'observations':0,'gripper_transitions':0,'controller_max_abs':0.,'prefixes':0,'model_receipts':0};paths={}
    def verify(folder,ep,t,a):
        assert len(t)==len(a)+1 and t[0]['episode_action_index']==0 and ep['completed']
        for i,(s,r) in enumerate(zip(a,t[1:]),1):
            assert s['episode_action_index']==r['episode_action_index']==i and s['step']==ep['initial_step']+i and abs(s['sim_time']-ep['initial_time']-i/20)<1e-8
            assert s['actual_action'][7:]==[0.,0.,0.,0.,-1.] and len(s['actual_action'])==12
            obj=np.array(r['object_position']);target=np.array(r['target_site_position']);hand=np.array(r['gripper_site_position'])
            np.testing.assert_allclose([np.linalg.norm(obj[:2]-target[:2]),abs(obj[2]-target[2]),np.linalg.norm(obj-hand)],[r['target_xy_distance'],r['target_abs_z_distance'],r['gripper_object_distance']],rtol=0,atol=1e-14)
            assert native_predicate(r)==s['success']==r['native_success'];assert not s['success'] or i==len(a)
            if s['command_kind'] not in ('prefix','archived_reach','native_reach'):
                before=t[i-1];proposed=pose_command(s['target_world'],s['target_rotation'],before['gripper_site_position'],before['eef_site_rotation'],before['controller_origin_rotation'],s['actual_action'][6])
                if s['command_kind']!='grasp':proposed[:6]=np.clip(proposed[:6],-.3,.3)
                diff=float(np.max(np.abs(proposed-np.array(s['actual_action'][:7]))));checks['controller_max_abs']=max(checks['controller_max_abs'],diff)
                np.testing.assert_allclose(proposed,s['actual_action'][:7],rtol=0,atol=1e-12)
            g=np.clip(np.array(t[i-1]['gripper_current_action'])+np.array([-1.,1.])*.2*np.sign(s['actual_action'][6]),-1.,1.)
            np.testing.assert_allclose(g,r['gripper_current_action'],rtol=0,atol=1e-15);checks['gripper_transitions']+=1
        checks['commands']+=len(a)
        for h,x in ep['observations'].items():
            obs,m=read_bundle(folder/x['folder']);assert m==x['manifest'];assert m['provenance']['seed']==ep['origin'];checks['observations']+=1
        for x in ep['references'].values():
            for leaf,item in x['files'].items():assert sha256_file(folder/x['folder']/leaf)==item['sha256']
        assert ep['reference_storage_bytes']<=cfg['reference_storage_maximum_bytes']//cfg['simulator_jobs_maximum']
        provenance=read(folder/'provenance.json');assert provenance['gpu']==next(c['gpu'] for c in cfg['cases'] if c['origin']==ep['origin'])
        before=provenance['gpu_before'].split(',');assert int(before[1])<=512 and int(before[2])==0
    for case in cfg['cases']:
        origin=case['origin'];folder=mirror/'artifacts'/f'{tag}-e{origin}-prefix';ep=read(folder/'episode.json');t=lines(folder/'task-trace.jsonl');a=lines(folder/'steps.jsonl');verify(folder,ep,t,a);checks['prefixes']+=1
        assert ep['stage']=='prefix' and ep['held_precondition']==held_precondition(t)
        if native:
            expected=[]
            for index,receipt in enumerate(ep['prefix_queries']):
                exchange=mirror/'exchange'/f'e{origin}';obs,m=read_bundle(exchange/'observations'/receipt['observation']);arrays,cm=read_candidate(exchange/'candidates'/receipt['candidate'],m['digest'])
                assert m['instruction']==INSTRUCTION and m['provenance']['seed']==origin and m['provenance']['boundary']==('initial' if index==0 else f'after{16*index}')
                np.testing.assert_allclose(obs['robot0_eef_pos'],t[16*index]['gripper_site_position'],rtol=0,atol=1e-12)
                assert cm['runtime_profile']['precision']=='bfloat16' and cm['runtime_profile']['execution_profile']=='torch-reference'
                assert cm['digest']==receipt['manifest']['digest'] and cm['seed']==195 and receipt['denoising_steps']==5
                expected.extend(arrays['actions'][:16]);checks['model_receipts']+=1
            np.testing.assert_array_equal([s['actual_action'][:7] for s in a[:min(96,len(a))]],np.array(expected)[:min(96,len(a))])
        else:
            with np.load(base/'input/reach96.npz',allow_pickle=False) as z:reach=z['actions']
            np.testing.assert_array_equal([s['actual_action'][:7] for s in a[:min(96,len(a))]],reach[:min(96,len(a))])
        if ep.get('prefix_available'):
            assert len(a)==384 and not any(x['success'] for x in a)
            anchor=np.array(t[96]['gripper_site_position']);rot=np.array(t[96]['eef_site_rotation']);frozen=ep['grasp_target']
            q=t[108]['object_quaternion_wxyz'];objrot=Rotation.from_quat([q[1],q[2],q[3],q[0]]).as_matrix()
            goal,orientation,point=world_grasp(ep['mug_geometry'],case['grasp'],t[108]['object_position'],objrot,t[108]['eef_site_rotation'],read(base/'input/geometry.json')['pad']['pad_offset_local'])
            np.testing.assert_allclose(goal,frozen['position'],rtol=0,atol=1e-12);np.testing.assert_allclose(orientation,frozen['orientation'],rtol=0,atol=1e-12)
            for i in range(96):
                if i<12:g=anchor+np.array([0,0,.10]);r=rot
                else:
                    g=np.array(frozen['position']);r=frozen['orientation']
                    if phase(i)=='align':g+=np.array([0,0,.10])
                    elif phase(i) in ('lift','hold'):g+=np.array([0,0,.06])
                np.testing.assert_array_equal(a[96+i]['target_world'],g);np.testing.assert_array_equal(a[96+i]['target_rotation'],r);assert a[96+i]['actual_action'][6]==(-1. if i<52 else 1.)
            control=Controller(ep['frozen_geometry'],t[192]['eef_site_rotation'])
            for i in range(192):
                before=t[192+i];g,grip,_=control.target(i,before['object_position'],before['gripper_site_position']);assert grip==1. and control.release_index is None
                np.testing.assert_array_equal(a[192+i]['target_world'],g)
        preclose=a[147] if len(a)>=148 else None
        error=None if preclose is None else 1000*math.dist(t[148]['gripper_site_position'],preclose['target_world'])
        prefixes[origin]={'episode':ep,'task':t,'steps':a,'folder':folder,'preclose_position_error_mm':error}
    for case in cfg['cases']:
        origin=case['origin'];pre=prefixes[origin];ep0=pre['episode']
        if not ep0.get('prefix_available'):continue
        sequence=[(p,0) for p in PLANS]+[(r['plan'],1) for r in cfg['repeat_controls'] if r['origin']==origin]
        for plan,repeat in sequence:
            job=f'{tag}-e{origin}-{plan}-r{repeat}';folder=mirror/'artifacts'/job;ep=read(folder/'episode.json');t=lines(folder/'task-trace.jsonl');a=lines(folder/'steps.jsonl');verify(folder,ep,t,a);paths[job]=(a,t)
            validate_trace(a,t,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step'])
            np.testing.assert_array_equal([s['actual_action'] for s in a[:384]],[s['actual_action'] for s in pre['steps']])
            for count in (0,96,192,384):
                old,_=read_bundle(pre['folder']/'observations'/str(count));new,_=read_bundle(folder/'observations'/str(count));d={k:np.abs(new[k].astype(np.int16)-old[k].astype(np.int16)) for k in IMAGES}
                delta={'max_abs':max(int(x.max()) for x in d.values()),'changed_channels':sum(int(np.count_nonzero(x)) for x in d.values()),'proprio_exact':all(np.array_equal(new[k],old[k]) for k in KEYS if k not in IMAGES),'views_distinct':all(not np.array_equal(new[x],new[y]) for i,x in enumerate(IMAGES) for y in IMAGES[i+1:])}
                admission=admit_start(*state(pre['folder']/'states'/str(count)),*state(folder/'states'/str(count)),delta,cfg);assert admission==ep['admissions'][str(count)] and admission['development_admitted'];checks['admissions']+=1
            dt=ep['decision_target'];goal=np.array(t[384]['gripper_site_position'])+decision_delta(plan,dt['outward']);np.testing.assert_array_equal(goal,dt['position'])
            for i in range(384,min(416,len(a))):
                np.testing.assert_array_equal(a[i]['target_world'],goal);assert a[i]['actual_action'][6]==(1. if i<400 else -1.)
            for i in range(416,len(a)):
                np.testing.assert_array_equal(a[i]['target_world'],withdraw_goal(t[416]['gripper_site_position'],dt['outward'],i-416));assert a[i]['actual_action'][6]==0.
            motion=math.dist(t[400]['gripper_site_position'],goal) if len(t)>400 else None
            angle=math.degrees(Rotation.from_matrix(np.array(dt['orientation'])@np.array(t[400]['eef_site_rotation']).T).magnitude()) if len(t)>400 else None
            q=t[-1]['object_quaternion_wxyz'];tilt=math.degrees(math.acos(np.clip(1-2*(q[1]**2+q[2]**2),-1,1)))
            pos=np.array([r['object_position'] for r in t[-8:]]);span=float(np.linalg.norm(pos[:,None,:]-pos[None,:,:],axis=2).max())
            shifted=np.array(t[384]['object_position'])+decision_delta(plan,dt['outward'])
            row={'origin':origin,'plan':plan,'repeat':repeat,'job':job,'valid':True,'held':ep0['held_precondition']['pass'],'success':ep['success'],'commands':len(a),'seconds':ep['seconds'],
                'motion_error_m':motion,'motion_angle_deg':angle,'actual_hand_adjustment_mm':1000*math.dist(t[384]['gripper_site_position'],t[400]['gripper_site_position']) if len(t)>400 else None,
                'static_geometry_score':geometry_score(shifted,t[384]['target_site_position']),**{f'actual{h}_score':geometry_score(t[h]['object_position'],t[h]['target_site_position']) for h in (416,448) if len(t)>h},
                'final_xy_mm':1000*t[-1]['target_xy_distance'],'final_hand_mm':1000*t[-1]['gripper_object_distance'],'final_tilt_deg':tilt,
                'usable':bool(ep['success'] and tilt<=10 and t[-1]['coffee_machine_contact'] and not t[-1]['counter_contact'] and span<=.002),
                'episode_sha256':sha256_file(folder/'episode.json'),'steps_sha256':sha256_file(folder/'steps.jsonl'),'task_sha256':sha256_file(folder/'task-trace.jsonl')}
            allrows.append(row)
            if repeat:
                original=job.rsplit('-r',1)[0]+'-r0';assert paths[original]==paths[job]
    model_results=[read(x) for x in (mirror/'artifacts').glob('*/model-result.json')]
    model_queries=sum(x['queries'] for x in model_results)
    if native:
        assert len(model_results)==8 and model_queries<=48 and model_queries==checks['model_receipts']
        assert all(x['status']=='completed' and x['queries']<=6 for x in model_results)
        assert sum(x['episode']['model_calls'] for x in prefixes.values())==model_queries
    primary=[r for r in allrows if not r['repeat']];panel=summarize(primary,origins,cfg)
    prep=[{'origin':o,'prefix_available':x['episode'].get('prefix_available'),'held_precondition':x['episode']['held_precondition'],'preclose_position_error_mm':x['preclose_position_error_mm'],'prefix_seconds':x['episode']['seconds']} for o,x in prefixes.items()]
    report={'schema':'wmd.varied-release-audit.v1','cohort':cohort,'prefixes':prep,'primary_branches':len(primary),'technical_replays':len(allrows)-len(primary),'known_primary_successes':sum(r['success'] for r in primary),'known_primary_failures':sum(not r['success'] for r in primary),'unavailable_primary_slots':24-len(primary),'unknown_attempted_outcomes':0,'invalid_attempts':0,'panel':panel,'rows':allrows,'checks':checks,
      'prior_hashes_unchanged':len(freeze['prior_evidence_sha256']),'source_hashes':len(freeze['source_sha256']),'input_hashes':len(freeze['input_sha256']),'terminal_jobs':len(closing['jobs']),'model_queries':model_queries,'model_jobs':len(model_results),'model_gpu_job_seconds':sum(x['elapsed_seconds'] for n,x in closing['jobs'].items() if n.endswith('-model')),'simulator_job_seconds':sum(x['episode']['seconds'] for x in prefixes.values())+sum(r['seconds'] for r in allrows),'closing_gpus':closing['gpus'],'closing_compute_apps':closing['compute_apps'],'freeze_sha256':sha256_file(base/'freeze.json'),'learning_gate_pass':panel['learning_gate_pass'],
      'audit_limits':['Controller recomputation uses1e-12 normalized-command arithmetic tolerance; frozen reach/prefix/replay arrays stay exact.','Grasp local mesh geometry and carry target height are source-recorded and pinned, not recompiled in this CPU audit. Online physics positions and native predicates are independently checked.','Static current-geometry and actual-future scores use private physical state and are analyst-only, not deployed visual baselines.']}
    dest=ROOT/'diagnostics'/name/'evidence';dest.mkdir(parents=True,exist_ok=True);(dest/'final-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','prefixes','panel')},indent=2));print(json.dumps(panel,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cohort',choices=('varied','native_reach','replication'),default='varied');audit(p.parse_args().cohort)
