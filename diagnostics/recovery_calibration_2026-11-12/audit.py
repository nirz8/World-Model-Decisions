"""Stdlib audit of short calibration commands, states and physical diagnostics."""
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
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:private=json.load(f)
    return private,read(p/'initial-physics.json')


def audit_episode(root,base,job,origin,plan,repeat):
    out=root/'outputs/dgx_limits_2026-11-04'/job;ep=read(out/'episode.json')
    incoming=base/('input02' if (base/'allocation02.json').exists() else 'input')
    ss=lines(out/'steps.jsonl');tt=lines(out/'task-trace.jsonl');cfg=read(incoming/'protocol.json')
    prefix=read(incoming/'prefixes'/f'origin{origin}.json');pack=read(incoming/'pack.json')
    case=next(x for x in pack['cases'] if x['origin']==origin)
    assert ep['status']=='completed' and ep['full_task_outcome'] is None and ep['model_calls']==0
    assert ep['origin']==origin and ep['plan']==plan and ep['repeat']==repeat
    n=ep['actions_executed'];assert 96<n<=160 and len(ss)==n and len(tt)==n+1
    assert ep['calibration_complete']==(n==160)
    source=[]
    for chunk in prefix['source_chunks']:source+=read_commands(incoming/'candidates'/chunk/'candidate.npz',32)[:16]
    assert source==prefix['actions']==[x['actual_action'][:7] for x in ss[:96]]
    commands=read_commands(out/'commands.npz',n-96)
    assert commands==[x['actual_action'][:7] for x in ss[96:]]
    original=read_commands(incoming/'candidates'/case['candidate']/'candidate.npz',32)
    unpaired=ep.get('unpaired_due_preserved_setup_failure',False)
    if unpaired:assert (origin,plan,repeat)==(218,'base_hold',1) and cfg['frame_setup_amendment']==2
    if repeat and not unpaired:
        recorded=base/'recorded'/f'e{origin}-{plan}';manifest=read(recorded/'manifest.json')
        assert sha256_file(recorded/'commands.npz')==manifest['commands_sha256']
        assert commands==read_commands(recorded/'commands.npz',manifest['command_count'])
    if plan=='base_hold':
        assert commands==(original+[[0.]*6+[original[-1][6]] for _ in range(32)])[:n-96]
    max_feedback_error=0.
    for i,(s,t) in enumerate(zip(ss,tt[1:]),1):
        assert s['episode_action_index']==t['episode_action_index']==i
        assert s['step']==ep['initial_step']+i and abs(s['sim_time']-ep['initial_time']-i/20)<1e-8
        assert s['actual_action'][7:]==[0.,0.,0.,0.,-1.] and s['success']==t['native_success']
        assert s['command_kind']==('prefix' if i<=96 else 'calibration')
        if i>96 and plan!='base_hold' and not repeat:
            k=i-97;side=-1 if plan=='recover_minus' else 1
            offset=[0.,0.,.04 if 4<=k<28 or k>=52 else 0.]
            if 16<=k<28:offset[1]=side*.04
            r=ep['robot_origin_rotation'];anchor=ep['anchor_world'];current=tt[i-1]['eef_position']
            target=[anchor[j]+sum(r[j][h]*offset[h] for h in range(3)) for j in range(3)]
            current_r=s['command_origin_rotation']
            error=[sum(current_r[j][h]*(target[j]-current[j]) for j in range(3)) for h in range(3)]
            expected=[max(-.8,min(.8,e/.05)) for e in error]+[0.,0.,0.,-1. if k<44 else 1.]
            delta=max(abs(a-b) for a,b in zip(commands[k],expected));assert delta<=1e-12
            max_feedback_error=max(max_feedback_error,delta)
    positives=[x['episode_action_index'] for x in tt if x['native_success']]
    assert (positives==[n]) if ep['native_success_observed'] else not positives
    assert n==160 or ep['native_success_observed']
    admissions={}
    refs=incoming/'references'/f'origin{origin}'
    for name,ref,obs in [('initial','initial',prefix['initial_observation']),('decision','decision',prefix['decision_observation'])]+([('after32','baseline128',case['baseline128_observation'])] if plan=='base_hold' and n>=128 else []):
        count=0 if name=='initial' else 96 if name=='decision' else 128
        delta=legal_delta(incoming/'observations'/obs/'observation.npz',out/ep['observations'][str(count)]['folder']/'observation.npz')
        check=admit_start(*state(refs/ref),*state(out/name),delta,cfg)
        assert check==ep['admissions'][name] and check['development_admitted'];admissions[name]=check
    for folder,entry in ep['references'].items():
        for name,record in entry['files'].items():
            f=out/folder/name;assert sha256_file(f)==record['sha256'] and f.stat().st_size==record['bytes']
            if 'uncompressed_sha256' in record:
                raw=gzip.open(f,'rb').read();assert len(raw)==record['uncompressed_bytes'] and hashlib.sha256(raw).hexdigest()==record['uncompressed_sha256']
    assert sum(v['bytes'] for x in ep['references'].values() for v in x['files'].values())==ep['reference_storage_bytes']
    metric=None
    if n==160 and plan!='base_hold':
        anchor=ep['anchor_world'];r=ep['robot_origin_rotation']
        def rel(k):
            d=[tt[96+k]['eef_position'][j]-anchor[j] for j in range(3)]
            return [sum(r[j][h]*d[j] for j in range(3)) for h in range(3)]
        metric={'retreat_m':rel(16)[2],'signed_lateral_m':(-1 if plan=='recover_minus' else 1)*rel(28)[1],
                'return_error_m':math.dist(tt[140]['eef_position'],anchor),'lift_m':rel(64)[2]}
        metric['checks']={'retreat':metric['retreat_m']>=cfg['retreat_minimum_m'],
                          'lateral':metric['signed_lateral_m']>=cfg['lateral_minimum_m'],
                          'return':metric['return_error_m']<=cfg['return_maximum_error_m'],
                          'lift':metric['lift_m']>=cfg['lift_minimum_m']}
        metric['passed']=all(metric['checks'].values())
    diagnostic=None
    if n==160:
        contact=sum(x['both_finger_contact_proxy'] for x in tt[-8:]);height=tt[-1]['object_position'][2]-tt[96]['object_position'][2]
        diagnostic={'last8_contact_count':contact,'mug_height_delta_from96_m':height,
                    'held_lift_proxy':contact>=cfg['held_contact_minimum_last8'] and height>=cfg['held_lift_minimum_m']}
    replay_check=None
    if repeat and not unpaired:
        first=root/'outputs/dgx_limits_2026-11-04'/f'rc01-e{origin}-{plan}-r0';fep=read(first/'episode.json')
        assert fep['actions_executed']==n
        delta=legal_delta(first/fep['observations'][str(n)]['folder']/'observation.npz',out/ep['observations'][str(n)]['folder']/'observation.npz')
        replay_check=admit_start(*state(first/'terminal'),*state(out/'terminal'),delta,cfg)
        assert replay_check['development_admitted']
    jr=read(root/'outputs/jobs'/job/'result.json');js=read(root/'outputs/jobs'/job/'job.json');prov=read(out/'provenance.json')
    allocation=read(base/('allocation02.json' if (base/'allocation02.json').exists() else 'allocation.json'));assert jr['state']=='succeeded' and js['timeout_seconds']==180
    assert js['git_commit']==prov['source_commit']==allocation['source_commit'] and js['git_status']==''
    uuid,used,util=[x.strip() for x in prov['gpu_before'].split(',')]
    assert int(used)<=512 and int(util)==0 and uuid not in read(root/'configs/dgx-exclusions.json')['excluded_gpu_uuids']
    return {'origin':origin,'plan':plan,'repeat':repeat,'job':job,'commands_checked':n,
            'native_success_observed':ep['native_success_observed'],'full_task_outcome':None,'calibration_complete':ep['calibration_complete'],
            'admissions':admissions,'exact_command_replay':bool(repeat and not unpaired),'unpaired_due_preserved_setup_failure':unpaired,'replay_endpoint_admission':replay_check,
            'motion':metric,'grasp_diagnostic':diagnostic,'maximum_feedback_recompute_error':max_feedback_error,
            'reference_storage_bytes':ep['reference_storage_bytes'],'job_result':jr,'provenance_sha256':sha256_file(out/'provenance.json')}
