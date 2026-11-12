"""Independent stdlib source-command, pose, native telemetry and replay audit."""
import gzip
import hashlib
import json
import math
from pathlib import Path
from wmd.assets import sha256_file
from wmd.coffee_sampling import legal_delta
from wmd.comparison import admit_start
from wmd.recovery_calibration import read_commands

def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')
def transpose(a):return list(map(list,zip(*a)))
def mm(a,b):return [[sum(x*y for x,y in zip(row,col)) for col in zip(*b)] for row in a]
def mv(a,b):return [sum(x*y for x,y in zip(row,b)) for row in a]


def rotvec(r):
    # Stable matrix -> quaternion -> principal axis-angle, independent of SciPy.
    trace=sum(r[i][i] for i in range(3))
    if trace>0:
        s=2*math.sqrt(trace+1);q=[s/4,(r[2][1]-r[1][2])/s,(r[0][2]-r[2][0])/s,(r[1][0]-r[0][1])/s]
    else:
        i=max(range(3),key=lambda j:r[j][j]);j=(i+1)%3;k=(i+2)%3
        s=2*math.sqrt(max(0,1+r[i][i]-r[j][j]-r[k][k]));q=[0.]*4
        q[0]=(r[k][j]-r[j][k])/s;q[i+1]=s/4;q[j+1]=(r[j][i]+r[i][j])/s;q[k+1]=(r[k][i]+r[i][k])/s
    norm=math.sqrt(sum(x*x for x in q));q=[x/norm for x in q]
    if q[0]<0:q=[-x for x in q]
    n=math.sqrt(sum(x*x for x in q[1:]));return [0.,0.,0.] if n<1e-14 else [x*2*math.atan2(n,q[0])/n for x in q[1:]]


def audit_episode(root,base,job,origin,plan,repeat):
    out=root/'outputs/dgx_limits_2026-11-04'/job;ep=read(out/'episode.json');ss=lines(out/'steps.jsonl');tt=lines(out/'task-trace.jsonl')
    incoming=base/'input';cfg=read(incoming/'protocol.json');allocation=read(base/'allocation.json')
    assert ep['status']=='completed' and ep['model_calls']==0 and ep['privileged_geometry_proposer']
    assert (ep['origin'],ep['plan'],ep['repeat'])==(origin,plan,repeat)
    n=ep['actions_executed'];assert 96<n<=192 and len(ss)==n and len(tt)==n+1 and ep['calibration_complete']==(n==192)
    assert ep['full_task_outcome']==(True if ep['native_success_observed'] else None)
    prefix=read(incoming/'prefixes'/f'origin{origin}.json');pack=read(incoming/'pack.json');case=next(x for x in pack['cases'] if x['origin']==origin)
    source=[]
    for c in prefix['source_chunks']:source+=read_commands(incoming/'candidates'/c/'candidate.npz',32)[:16]
    assert source==prefix['actions']==[x['actual_action'][:7] for x in ss[:96]]
    commands=read_commands(out/'commands.npz',n-96);assert commands==[x['actual_action'][:7] for x in ss[96:]]
    original=read_commands(incoming/'candidates'/case['candidate']/'candidate.npz',32)
    if plan=='base_hold':assert commands==(original+[[0.]*6+[original[-1][6]] for _ in range(64)])[:n-96]
    if repeat:
        folder=base/'recorded'/f'e{origin}-{plan}';m=read(folder/'manifest.json')
        assert sha256_file(folder/'commands.npz')==m['commands_sha256']
        assert commands==read_commands(folder/'commands.npz',m['command_count'])
    maximum_error=0.;checks=0
    for i,(s,t) in enumerate(zip(ss,tt[1:]),1):
        assert s['episode_action_index']==t['episode_action_index']==i and s['step']==ep['initial_step']+i
        assert abs(s['sim_time']-ep['initial_time']-i/20)<1e-8 and s['actual_action'][7:]==[0.,0.,0.,0.,-1.]
        assert s['success']==t['native_success'] and s['command_kind']==('prefix' if i<=96 else 'calibration')
        if i<=96 or plan=='base_hold':continue
        k=i-97;frame=s['command_origin_rotation'];current=tt[i-1]
        if k<12:target=[a+b for a,b in zip(ep['anchor_world'],[0,0,.1])];target_r=ep['initial_eef_site_rotation']
        else:
            frozen=ep['frozen_geometry_target'];assert frozen['episode_action_index']==108
            target=list(frozen['eef_target_world']);target_r=frozen['eef_rotation_world']
            if k<32:target[2]+=.1
            elif k>=68:target[2]+=.06
        assert max(abs(a-b) for a,b in zip(target,s['target_world']))<1e-12
        assert max(abs(a-b) for ra,rb in zip(target_r,s['target_rotation_world']) for a,b in zip(ra,rb))<1e-12
        if not repeat:
            linear=mv(transpose(frame),[a-b for a,b in zip(target,current['eef_position'])])
            angular=mv(transpose(frame),rotvec(mm(target_r,transpose(current['eef_site_rotation']))))
            expected=[max(-.8,min(.8,x/scale)) for values,scale in ((linear,.05),(angular,.5)) for x in values]+[-1. if k<52 else 1.]
            error=max(abs(a-b) for a,b in zip(expected,commands[k]));assert error<1e-10
            maximum_error=max(maximum_error,error);checks+=1
    positives=[x['episode_action_index'] for x in tt if x['native_success']]
    assert (positives==[n]) if ep['native_success_observed'] else not positives
    assert n==192 or ep['native_success_observed']
    admissions={};ref=incoming/'references'/f'origin{origin}'
    for name,rname,obs,count in [('initial','initial',prefix['initial_observation'],0),('decision','decision',prefix['decision_observation'],96)]+([('after32','baseline128',case['baseline128_observation'],128)] if plan=='base_hold' and n>=128 else []):
        delta=legal_delta(incoming/'observations'/obs/'observation.npz',out/ep['observations'][str(count)]['folder']/'observation.npz')
        check=admit_start(*state(ref/rname),*state(out/name),delta,cfg);assert check==ep['admissions'][name] and check['development_admitted'];admissions[name]=check
    total=0
    for name,snapshot in ep['references'].items():
        for file,r in snapshot['files'].items():
            p=out/name/file;assert sha256_file(p)==r['sha256'] and p.stat().st_size==r['bytes'];total+=r['bytes']
            if 'uncompressed_sha256' in r:
                raw=gzip.open(p,'rb').read();assert len(raw)==r['uncompressed_bytes'] and hashlib.sha256(raw).hexdigest()==r['uncompressed_sha256']
    assert total==ep['reference_storage_bytes']
    replay=None
    if repeat:
        first=root/'outputs/dgx_limits_2026-11-04'/f'tg01-e{origin}-{plan}-r0';previous=read(first/'episode.json');assert previous['actions_executed']==n
        delta=legal_delta(first/previous['observations'][str(n)]['folder']/'observation.npz',out/ep['observations'][str(n)]['folder']/'observation.npz')
        replay=admit_start(*state(first/'terminal'),*state(out/'terminal'),delta,cfg);assert replay['development_admitted']
    diagnostic=None
    if n==192:
        contact=sum(x['both_finger_contact_proxy'] for x in tt[-8:]);height=tt[-1]['object_position'][2]-tt[96]['object_position'][2]
        diagnostic={'last8_contact_count':contact,'mug_height_delta_from96_m':height,
                    'last8_counter_contact_count':sum(x['counter_contact'] for x in tt[-8:]),
                    'held_lift_proxy':contact>=4 and height>=.02}
    poses={}
    if plan!='base_hold':
        for phase,relative in [('align',32),('descend',52),('close',68),('lift',88),('hold',96)]:
            index=96+relative
            if n<index:continue
            st=ss[index-1];actual=tt[index]
            err=math.degrees(math.sqrt(sum(x*x for x in rotvec(mm(st['target_rotation_world'],transpose(actual['eef_site_rotation']))))))
            poses[phase]={'position_error_m':math.dist(st['target_world'],actual['eef_position']),'orientation_error_degrees':err}
        if 'descend' in poses:poses['preclose_screen']=poses['descend']['position_error_m']<=.01 and poses['descend']['orientation_error_degrees']<=10
    jr=read(root/'outputs/jobs'/job/'result.json');js=read(root/'outputs/jobs'/job/'job.json');prov=read(out/'provenance.json')
    assert jr['state']=='succeeded' and js['timeout_seconds']==180 and js['git_status']==''
    assert js['git_commit']==prov['source_commit']==allocation['source_commit']
    uuid,used,util=[x.strip() for x in prov['gpu_before'].split(',')]
    assert int(used)<=512 and int(util)==0 and uuid not in read(root/'configs/dgx-exclusions.json')['excluded_gpu_uuids']
    return {'origin':origin,'plan':plan,'repeat':repeat,'job':job,'commands_checked':n,'calibration_complete':ep['calibration_complete'],
            'native_success_observed':ep['native_success_observed'],'full_task_outcome':ep['full_task_outcome'],
            'admissions':admissions,'exact_command_replay':bool(repeat),'replay_endpoint_admission':replay,
            'grasp_diagnostic':diagnostic,'pose_diagnostics':poses,'feedback_commands_recomputed':checks,
            'maximum_feedback_recompute_error':maximum_error,'reference_storage_bytes':total,'job_result':jr,
            'geometry_file_sha256':sha256_file(out/'geometry.npz'),'provenance_sha256':sha256_file(out/'provenance.json')}
