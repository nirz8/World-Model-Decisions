"""Stdlib audit of every command, continuation conditioning and native task fact."""
import gzip,hashlib,json
from pathlib import Path
from wmd.assets import sha256_file
from wmd.coffee_qualification import validate_trace,require_observation
from wmd.coffee_sampling import legal_delta
from wmd.comparison import admit_start
from wmd.grasp_completion import continuation_steps
from wmd.recovery_calibration import read_commands
from wmd.core import digest

def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')

def audit_episode(root,run,job,origin,plan,stream,calls):
    out=root/'outputs/dgx_limits_2026-11-04'/job;ep=read(out/'episode.json');ss=lines(out/'steps.jsonl');tt=lines(out/'task-trace.jsonl')
    assert (ep['origin'],ep['plan'],ep['continuation_seed'])==(origin,plan,stream)
    check=validate_trace(ss,tt,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step'])
    n=check['commands_checked'];incoming=run/'input';cfg=read(incoming/'protocol.json');prefix=read(incoming/'prefixes'/f'origin{origin}.json')
    original=[]
    for name in prefix['source_chunks']:original+=read_commands(incoming/'candidates'/name/'candidate.npz',32)[:16]
    assert original==prefix['actions']==[x['actual_action'][:7] for x in ss[:96]]
    folder=incoming/'recorded'/f'e{origin}-{plan}';m=read(folder/'manifest.json')
    assert m['command_count']==96 and sha256_file(folder/'commands.npz')==m['commands_sha256']
    recorded=read_commands(folder/'commands.npz',96)
    assert [x['actual_action'][:7] for x in ss[96:192]]==recorded[:max(0,min(n-96,96))]
    assert [x['command_kind'] for x in ss]==['prefix']*96+['recorded_grasp']*max(0,min(n-96,96))+['continuation']*max(0,n-192)
    admissions={}
    for name,ref,obs in [('initial',incoming/'references'/f'origin{origin}'/'initial',prefix['initial_observation']),
                          ('decision',incoming/'references'/f'origin{origin}'/'decision',prefix['decision_observation'])]:
        receipt=ep[name];delta=legal_delta(incoming/'observations'/obs/'observation.npz',run/'observations'/receipt['observation']/'observation.npz')
        c=admit_start(*state(ref),*state(out/name),delta,cfg);assert c==ep['admissions'][name] and c['development_admitted'];admissions[name]=c
    if 'aftergrasp' in ep['admissions']:
        endpoint=read(incoming/'endpoints'/f'e{origin}-{plan}'/'endpoint.json')
        for name,data in endpoint['reference_files'].items():assert sha256_file(incoming/'endpoints'/f'e{origin}-{plan}'/'state'/name)==data['sha256']
        delta=legal_delta(incoming/'observations'/endpoint['observation']/'observation.npz',run/'observations'/ep['handoff']['observation']/'observation.npz')
        c=admit_start(*state(incoming/'endpoints'/f'e{origin}-{plan}'/'state'),*state(out/'aftergrasp'),delta,cfg)
        assert c==ep['admissions']['aftergrasp'] and c['development_admitted'];admissions['aftergrasp']=c
    else:assert ep['success'] and n<=192
    indexed={x['candidate']:x for x in calls if x['session']==job};assert len(indexed)==len(ep['chunks'])<=26
    previous=ep['handoff'];offset=192
    for chunk in ep['chunks']:
        name=chunk['candidate'];call=indexed[name];manifest=read(run/'candidates'/name/'manifest.json')
        assert manifest==call['manifest'] and digest({k:v for k,v in manifest.items() if k!='digest'})==manifest['digest']
        f=run/'candidates'/name/'candidate.npz';assert sha256_file(f)==manifest['sha256'] and f.stat().st_size==manifest['bytes']
        obs_manifest=read(run/'observations'/previous['observation']/'manifest.json')
        require_observation(obs_manifest,origin,1,1,offset)
        assert obs_manifest==previous['observation_manifest'] and call['observation']==previous['observation']
        assert manifest['input_digest']==obs_manifest['digest'] and manifest['seed']==stream and call['denoising_steps']==5 and call['purpose']=='continuation'
        assert sha256_file(run/'observations'/previous['observation']/'observation.npz')==obs_manifest['sha256']
        assert manifest['runtime_profile'].get('joint_denoising_steps',5)==5
        requested=continuation_steps(offset);executed=min(requested,n-offset)
        assert chunk['requested_steps']==requested and chunk['steps_executed']==executed and chunk['total_actions']==offset+executed
        assert chunk['candidate_digest']==manifest['digest'] and chunk['steps']==ss[offset:offset+executed]
        assert read_commands(f,32)[:executed]==[x['actual_action'][:7] for x in ss[offset:offset+executed]]
        offset+=executed;previous=chunk
    assert offset==n if n>=192 else not ep['chunks']
    total=0
    for name,snapshot in ep['references'].items():
        for file,data in snapshot['files'].items():
            f=out/name/file;assert sha256_file(f)==data['sha256'] and f.stat().st_size==data['bytes'];total+=data['bytes']
            if 'uncompressed_sha256' in data:
                raw=gzip.open(f,'rb').read();assert len(raw)==data['uncompressed_bytes'] and hashlib.sha256(raw).hexdigest()==data['uncompressed_sha256']
    assert total==ep['reference_storage_bytes']
    allocation=read(run.parent/'allocation.json');j=read(root/'outputs/jobs'/job/'job.json');result=read(root/'outputs/jobs'/job/'result.json');prov=read(out/'provenance.json')
    assert result['state']=='succeeded' and j['timeout_seconds']==700 and j['git_status']==''
    assert j['git_commit']==prov['source_commit']==allocation['source_commit']
    uuid,used,util=[x.strip() for x in prov['gpu_before'].split(',')]
    assert int(used)<=512 and int(util)==0 and uuid not in read(root/'configs/dgx-exclusions.json')['excluded_gpu_uuids']
    return {**check,'origin':origin,'plan':plan,'continuation_seed':stream,'success':ep['success'],
            'admissions':admissions,'model_queries':len(ep['chunks']),'reference_storage_bytes':total,
            'job_result':result,'final_task_facts':tt[-1],
            'first_continuation_contact':tt[192]['both_finger_contact_proxy'] if n>=192 else None}
