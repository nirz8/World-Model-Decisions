"""Independent stdlib command/state/native-outcome and model-prefix audit."""
import ast,gzip,hashlib,json,math,struct,zipfile
from pathlib import Path
from wmd.assets import sha256_file
from wmd.coffee_qualification import validate_trace
from wmd.coffee_sampling import legal_delta
from wmd.comparison import admit_start
from wmd.core import digest
from wmd.recovery_calibration import read_commands
from wmd.release_comparison import case_id,tail_actions,desired_actions,gpu_for_origin

def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')
def npz(p):
    out={}
    with zipfile.ZipFile(p) as z:
        for name in z.namelist():
            raw=z.read(name);assert raw[:6]==b'\x93NUMPY' and raw[6:8] in (b'\x01\x00',b'\x02\x00');width=2 if raw[6]==1 else 4
            n=struct.unpack('<H' if width==2 else '<I',raw[8:8+width])[0];h=ast.literal_eval(raw[8+width:8+width+n].decode('latin1'))
            assert not h['fortran_order'];out[name[:-4]]=(h['shape'],h['descr'],raw[8+width+n:])
    return out

def checked(folder,file):
    p=folder/file['file'];assert sha256_file(p)==file['sha256'];return npz(p)
def frame(z,index):
    shape,dtype,data=z;assert shape==(1,16,11,28,28) and dtype=='<f4' and len(data)==1*16*11*28*28*4
    n=28*28*4;return b''.join(data[(c*11+index)*n:(c*11+index+1)*n] for c in range(16))
def prefix_equal(a,b,indices):return all(frame(a,i)==frame(b,i) for i in indices)
def floats(z):
    shape,dtype,data=z;assert dtype in ('<f4','<f8');width=4 if dtype=='<f4' else 8
    return struct.unpack('<'+str(len(data)//width)+('f' if width==4 else 'd'),data)

def job_check(root,job,commit,timeout,gpu,prov):
    result=read(root/'outputs/jobs'/job/'result.json');spec=read(root/'outputs/jobs'/job/'job.json');p=read(prov)
    assert result['state']=='succeeded' and spec['git_commit']==p['source_commit']==commit and spec['git_status']=='' and spec['timeout_seconds']==timeout
    if gpu is not None:
        uuid,used,util=[x.strip() for x in p['gpu_before'].split(',')];assert int(used)<=512 and int(util)==0 and uuid not in read(root/'configs/dgx-exclusions.json')['excluded_gpu_uuids']
    return result

def audit_episode(root,base,job,row):
    out=root/'outputs/dgx_limits_2026-11-04'/job;ep=read(out/'episode.json');ss=lines(out/'steps.jsonl');tt=lines(out/'task-trace.jsonl');cfg=read(base/'input/protocol.json')
    assert all(ep[k]==row[k] for k in ('origin','grasp','plan','repeat')) and ep['status']=='completed' and ep['model_calls']==0
    result=validate_trace(ss,tt,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step']);n=len(ss);cid=case_id(row['origin'],row['grasp']);folder=base/'input/cases'/cid;m=read(folder/'manifest.json')
    p=read_commands(folder/'prefix.npz',384);tail=read_commands(folder/'tail.npz',184);assert tail==tail_actions(m['outward'],m['controller_frame'])
    assert p==[x[:7] for x in m['source_actual_actions']] and p==[x['actual_action'][:7] for x in ss[:384]]
    cm=read(base/'plans'/(cid+'-'+row['plan'])/'manifest.json');cp=base/'plans'/(cid+'-'+row['plan'])/'candidate.npz'
    assert sha256_file(cp)==cm['sha256'] and digest({k:v for k,v in cm.items() if k!='digest'})==cm['digest']==ep['candidate_digest']
    assert cm['input_digest']==m['decision_input_digest'];a=read_commands(cp,32)
    assert [x['actual_action'][:7] for x in ss[384:416]]==a[:max(0,min(n-384,32))]
    assert [x['actual_action'][:7] for x in ss[416:]]==tail[:max(0,n-416)]
    assert [x['command_kind'] for x in ss]==['prefix']*384+['decision']*max(0,min(n-384,32))+['shared_tail']*max(0,n-416)
    assert ep['nominal416_available']==(n>=416) and ep['literal_tail_sha256']==sha256_file(folder/'tail.npz')
    if n>=416:
        accumulator=tt[416]['gripper_current_action'];assert accumulator==([1.,-1.] if row['plan']=='open' else [-1.,1.])
        assert all(t['gripper_current_action']==accumulator for t in tt[417:])
    maximum=0.
    for t in tt:
        obj,target,hand=(t[k] for k in ('object_position','target_site_position','gripper_site_position'))
        ds=(math.dist(obj[:2],target[:2]),abs(obj[2]-target[2]),math.dist(obj,hand))
        maximum=max(maximum,max(abs(x-t[k]) for x,k in zip(ds,('target_xy_distance','target_abs_z_distance','gripper_object_distance'))));assert (ds[0]<.04 and ds[1]<.10 and ds[2]>.25)==t['native_success']
    assert maximum<=1e-12
    admissions={}
    for count in (0,96,192,384):
        ref=folder/'references'/str(count);delta=legal_delta(ref/'observation/observation.npz',out/ep['observations'][str(count)]['folder']/'observation.npz')
        c=admit_start(*state(ref/'state'),*state(out/'states'/str(count)),delta,cfg);assert c==ep['admissions'][str(count)] and c['development_admitted'];admissions[str(count)]=c
    total=0
    for ref in ep['references'].values():
        for file,data in ref['files'].items():
            path=out/ref['folder']/file;assert sha256_file(path)==data['sha256'] and path.stat().st_size==data['bytes'];total+=data['bytes']
            if 'uncompressed_sha256' in data:
                raw=gzip.open(path,'rb').read();assert len(raw)==data['uncompressed_bytes'] and hashlib.sha256(raw).hexdigest()==data['uncompressed_sha256']
    assert total==ep['reference_storage_bytes']
    replay={}
    if row['repeat']:
        first=root/'outputs/dgx_limits_2026-11-04'/job.replace('-r1','-r0');old=read(first/'episode.json');assert old['success']==ep['success'] and old['actions_executed']==n
        assert tt==lines(first/'task-trace.jsonl') and ss==lines(first/'steps.jsonl')
        for count in (416,n) if n>=416 else (n,):
            delta=legal_delta(first/old['observations'][str(count)]['folder']/'observation.npz',out/ep['observations'][str(count)]['folder']/'observation.npz')
            c=admit_start(*state(first/'states'/str(count)),*state(out/'states'/str(count)),delta,cfg);assert c['development_admitted'];replay[str(count)]=c
    jobresult=job_check(root,job,read(base/'allocation.json')['source_commit'],240,1,out/'provenance.json')
    return {**row,**result,'job':job,'success':ep['success'],'completed':True,'nominal416_available':ep['nominal416_available'],'candidate_digest':cm['digest'],'literal_tail_sha256':m['tail_sha256'],
            'admissions':admissions,'replay_admissions':replay,'entire_replay_path_exact':True if row['repeat'] else None,'geometry_frames':len(tt),'maximum_geometry_error':maximum,'reference_storage_bytes':total,'job_result':jobresult,'final_task_facts':tt[-1]}

def audit_model(root,base,stage,origin):
    folder=base/f'{stage}-e{origin}';done=read(folder/'completed.json');assert done['status']=='completed' and done['mode']==stage and done['origin']==origin
    prepared=done if stage=='prepare' else read(base/f'prepare-e{origin}'/'completed.json');prep=base/f'prepare-e{origin}'
    conditions={};sources={};checks=0;actions=0
    for cid,c in prepared['cases'].items():
        source=checked(prep,c['source']);sources[cid]=source
        assert sha256_file(prep/(cid+'-source.pt'))==c['source_pt_sha256']
        for plan,p in c['plans'].items():
            z=checked(prep,p['conditioned']);conditions[cid,plan]=z['latent'];stats=read(prep/'runtime.json')['stats'];desired=desired_actions(plan)
            normalized=[struct.unpack('<f',struct.pack('<f',2*((x-lo)/(hi-lo))-1))[0] for row in desired for x,lo,hi in zip(row,stats['actions_min'],stats['actions_max'])]
            tile=struct.pack('<'+'f'*224,*normalized)*56;assert frame(z['latent'],5)==tile and prefix_equal(z['latent'],source['base'],list(range(5))+list(range(6,11)))
            physical=read_commands(prep/'candidates'/(cid+'-'+plan)/'candidate.npz',32)
            assert max(abs(x-y) for a,b in zip(physical,desired) for x,y in zip(a,b))<=1e-6
            assert floats(z['actions'])==tuple(x for row in physical for x in row);actions+=1
    traces=[read(p) for p in sorted(folder.glob('trace*.json'))];assert len(traces)==done['generation_calls']
    for t in traces:
        z=checked(folder,t);assert z['output'][:2]==((1,16,11,28,28),'<f4');assert all(math.isfinite(x) for x in floats(z['output']))
        if t['kind'] in ('base','base_control'):
            assert t['steps']==5 and t['seed']==195 and t['conditioning']==5 and z['output']==sources[t['case']]['base'];continue
        condition=conditions[t['case'],t['plan']];assert prefix_equal(z['input'],condition,range(6)) and prefix_equal(z['input'],z['output'],range(6))
        assert t['previous_unchanged'] and t['action_equal'] and t['current_action_prefix_equal']
        assert t['seed']==(305 if t['kind']=='future' else 405)+t['repeat']
        assert t['steps']==(t['future_steps'] if t['kind']=='future' else 20) and t['conditioning']==(6 if t['kind']=='future' else 10)
        if t['kind']=='value':assert t['future_equal'] and prefix_equal(z['input'],z['output'],range(6,10))
        checks+=1
    for score in done['scores']:
        z=npz(folder/score['trace_file']);value=max(0,min(1,(math.fsum(struct.unpack('<'+'f'*12544,frame(z['output'],10)))/12544+1)/2));assert abs(value-score['value'])<=1e-6
        evidence=checked(folder,score['evidence_file']);assert evidence['latent']==z['input']
        if stage=='post':
            assert prefix_equal(evidence['encoded'],sources[score['case']]['clean_encoded'],range(7)) and prefix_equal(evidence['latent'],evidence['encoded'],range(7,10))
    expected=(51 if origin in (218,219) else 50) if stage=='prepare' else 9*len([x for x in read(base/'preprocess/input/pack.json')['cases'] if x['origin']==origin])
    assert len(traces)==expected
    result=job_check(root,'rc01-'+f'{stage}-e{origin}',read(base/'allocation.json')['source_commit'],1500,gpu_for_origin(origin),folder/'provenance.json')
    return {'stage':stage,'origin':origin,'generation_calls':len(traces),'conditioning_checks':checks,'action_conditions_checked':actions,'job_result':result}
