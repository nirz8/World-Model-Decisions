"""Independent source-array, servo, native-outcome, state and job audit."""
import gzip,hashlib,importlib.util,json,math
from pathlib import Path
from wmd.assets import sha256_file
from wmd.coffee_qualification import validate_trace
from wmd.coffee_sampling import legal_delta
from wmd.comparison import admit_start
from wmd.recovery_calibration import read_commands

def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')


def audit_episode(root,base,job,origin,plan,repeat):
    out=root/'outputs/dgx_limits_2026-11-04'/job;ep=read(out/'episode.json');ss=lines(out/'steps.jsonl');tt=lines(out/'task-trace.jsonl')
    incoming=base/'input';cfg=read(incoming/'protocol.json');allocation=read(base/'allocation.json')
    checked=validate_trace(ss,tt,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step']);n=len(ss)
    assert ep['status']=='completed' and ep['model_calls']==0 and ep['privileged_geometry_proposer']
    assert (ep['origin'],ep['plan'],ep['repeat'])==(origin,plan,repeat)
    prefix=read(incoming/'prefixes'/f'origin{origin}.json');source=[]
    for c in prefix['source_chunks']:source+=read_commands(incoming/'candidates'/c/'candidate.npz',32)[:16]
    assert source==prefix['actions']==[x['actual_action'][:7] for x in ss[:96]]
    assert read_commands(incoming/'recorded'/f'e{origin}-{plan}'/'commands.npz',96)==[x['actual_action'][:7] for x in ss[96:192]]
    commands=read_commands(out/'commands.npz',n-192);assert commands==[x['actual_action'][:7] for x in ss[192:]]
    spec=importlib.util.spec_from_file_location('old_servo_audit',root/'diagnostics/targeted_grasp_2026-11-12/audit.py')
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    initial=tt[192];f=ep['frozen_geometry'];mug=initial['object_position'];target=initial['target_site_position']
    norm=math.dist(mug[:2],target[:2]);outward=[(mug[j]-target[j])/norm for j in (0,1)]+[0.]
    desired=[target[j]+.015*outward[j] for j in (0,1)]+[target[2]-ep['object_bottom_offset'][2]+.003]
    assert max(abs(a-b) for a,b in zip(desired,f['desired_object_position']))<1e-12
    assert f['initial_object_position']==mug and max(abs(a-b) for a,b in zip(f['outward'],outward))<1e-12
    assert ep['initial_eef_site_rotation']==initial['eef_site_rotation']
    stable=0;release=None;anchor=None;maximum_error=0.;feedback=0
    for i,s in enumerate(ss[192:]):
        t=tt[192+i];eef=t['gripper_site_position'];obj=t['object_position']
        if release is None:
            stable=stable+1 if math.hypot(*(obj[j]-(desired[j]-.015*outward[j]) for j in (0,1)))<=.035 and abs(obj[2]-desired[2])<=.04 else 0
            if i>=192 and stable>=4:release=i;anchor=eef
        goal=list(desired)
        if release is None:
            if i<32:goal[:2]=mug[:2];goal[2]+=.025;phase='lift'
            elif i<112:goal[2]+=.025;phase='carry'
            else:phase='lower' if i<160 else 'settle'
            goal=[eef[j]+goal[j]-obj[j] for j in range(3)];grip=1.
        else:
            k=i-release;goal=list(anchor);grip=-1.
            if k<24:phase='open'
            else:
                goal[2]+=.045;phase='lift_open'
                if k>=56:goal=[goal[j]+.34*outward[j] for j in range(3)];phase='withdraw' if k<120 else 'hold'
        assert s['command_kind']=='placement' and s['phase']==phase and max(abs(a-b) for a,b in zip(goal,s['target_world']))<1e-12
        linear=helper.mv(helper.transpose(s['command_origin_rotation']),[goal[j]-eef[j] for j in range(3)])
        angular=helper.mv(helper.transpose(s['command_origin_rotation']),helper.rotvec(helper.mm(ep['initial_eef_site_rotation'],helper.transpose(t['eef_site_rotation']))))
        expected=[max(-.3,min(.3,x/scale)) for values,scale in ((linear,.05),(angular,.5)) for x in values]+[grip]
        err=max(abs(a-b) for a,b in zip(expected,commands[i]));maximum_error=max(maximum_error,err)
        if not repeat:assert err<1e-10;feedback+=1
    assert ep['release_relative_index']==release and ep['release_position']==anchor
    assert all(x['command_kind']==('prefix' if i<96 else 'grasp') for i,x in enumerate(ss[:192]))
    admissions={}
    for count,ref,obs in [(0,incoming/'references'/f'origin{origin}'/'initial',prefix['initial_observation']),
                          (96,incoming/'references'/f'origin{origin}'/'decision',prefix['decision_observation']),
                          (192,incoming/'endpoints'/f'e{origin}-{plan}'/'state',read(incoming/'endpoints'/f'e{origin}-{plan}'/'endpoint.json')['observation'])]:
        delta=legal_delta(incoming/'observations'/obs/'observation.npz',out/ep['observations'][str(count)]['folder']/'observation.npz')
        check=admit_start(*state(ref),*state(out/'states'/str(count)),delta,cfg);assert check==ep['admissions'][str(count)] and check['development_admitted'];admissions[str(count)]=check
    carry=incoming/'carry384'/f'e{origin}-{plan}'
    previous=read(carry/'prefix.json')
    assert [x['actual_action'] for x in ss[:384]]==previous['actual_actions']
    delta=legal_delta(carry/'observation/observation.npz',out/ep['observations']['384']['folder']/'observation.npz')
    check=admit_start(*state(carry/'state'),*state(out/'states/384'),delta,cfg)
    assert check['development_admitted'];admissions['384']=check
    total=0
    for key,ref in ep['references'].items():
        for file,r in ref['files'].items():
            p=out/ref['folder']/file;assert sha256_file(p)==r['sha256'] and p.stat().st_size==r['bytes'];total+=r['bytes']
            if 'uncompressed_sha256' in r:
                raw=gzip.open(p,'rb').read();assert len(raw)==r['uncompressed_bytes'] and hashlib.sha256(raw).hexdigest()==r['uncompressed_sha256']
    assert total==ep['reference_storage_bytes']
    replay=None
    if repeat:
        first=root/'outputs/dgx_limits_2026-11-04'/f'pr02-e{origin}-{plan}-r0';previous=read(first/'episode.json')
        assert previous['actions_executed']==n and previous['success']==ep['success']
        assert commands==read_commands(first/'commands.npz',n-192)
        delta=legal_delta(first/previous['observations'][str(n)]['folder']/'observation.npz',out/ep['observations'][str(n)]['folder']/'observation.npz')
        replay=admit_start(*state(first/'states'/str(n)),*state(out/'states'/str(n)),delta,cfg);assert replay['development_admitted']
    jr=read(root/'outputs/jobs'/job/'result.json');js=read(root/'outputs/jobs'/job/'job.json');prov=read(out/'provenance.json')
    assert jr['state']=='succeeded' and js['timeout_seconds']==240 and js['git_status']==''
    assert js['git_commit']==prov['source_commit']==allocation['source_commit']
    uuid,used,util=[x.strip() for x in prov['gpu_before'].split(',')]
    assert int(used)<=512 and int(util)==0 and uuid not in read(root/'configs/dgx-exclusions.json')['excluded_gpu_uuids']
    final=tt[-1];q=final['object_quaternion_wxyz'];tilt=math.degrees(math.acos(max(-1,min(1,1-2*(q[1]**2+q[2]**2)))))
    return {'origin':origin,'plan':plan,'repeat':repeat,'job':job,'success':ep['success'],**checked,
            'release_index':None if release is None else 192+release,'final_xy_mm':1000*final['target_xy_distance'],
            'final_hand_distance_mm':1000*final['gripper_object_distance'],'final_tilt_degrees':tilt,
            'final_machine_contact':final['coffee_machine_contact'],'final_counter_contact':final['counter_contact'],
            'admissions':admissions,'exact_command_replay':bool(repeat),'replay_endpoint_admission':replay,
            'feedback_commands_recomputed':feedback,'maximum_feedback_recompute_error':maximum_error,
            'reference_storage_bytes':total,'job_result':jr,'provenance_sha256':sha256_file(out/'provenance.json')}
