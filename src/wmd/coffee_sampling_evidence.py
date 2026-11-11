"""Independent outcome/command audit and finite export of the sampling contrast."""
import gzip
import hashlib
import json
from pathlib import Path
import tarfile

from .assets import sha256_file
from .coffee_sampling import ORIGINS,STREAMS,require_protocol,summarize
from .coffee_qualification import native_predicate,validate_trace,require_observation
from .comparison_execution import bundle
from .pilot_exchange import publish

def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(s) for s in Path(p).read_text().splitlines()]

def verify(run,artifacts,arrays=False):
    spec=read(run/'run.json');p=spec['protocol'];require_protocol(p);r=read(run/'result.json')
    baseline=read(run/'cached-baseline.json')['branches'];frozen=read(run/'frozen-plans-and-selectors.json')
    assert r['status']=='completed' and not r.get('cleanup_errors')
    assert r['summary']==summarize(r['branches'],baseline,frozen['values'])
    expected={(o,s) for o in ORIGINS for s in STREAMS}
    assert {(x['origin'],x['continuation_seed']) for x in r['branches']}==expected and len(r['branches'])==12
    assert len(r['technical_controls'])==4 and {x['origin'] for x in r['technical_controls']}==set(ORIGINS)
    calls={x['candidate']:x for x in r['model_calls']};assert len(calls)==len(r['model_calls'])<=368
    assert len([x for x in calls.values() if x['purpose']=='compatibility'])==4
    assert len([x for x in calls.values() if x['purpose']=='alternative'])==4
    used=set();commands=0;details=[]
    if arrays:
        from .candidate_bundle import read_candidate
        for o in ORIGINS:
            prefix=read(run/'prefixes'/f'origin{o}.json');actual=[]
            for name in prefix['source_chunks']:
                m=bundle(run/'prefix_candidates'/name,'wmd.candidate.v1')
                data,_=read_candidate(run/'prefix_candidates'/name,m['input_digest'])
                actual+=data['actions'][:16].tolist()
            assert actual==prefix['actions'] and len(actual)==96
    for row in r['technical_controls']+r['branches']:
        technical=bool(row.get('technical_only'));o=row['origin'];base=artifacts/row['sim_job'];e=read(base/'episode.json')
        steps=lines(base/'steps.jsonl');task=lines(base/'task-trace.jsonl');assert row['actions']==len(steps)
        assert row['valid_start'] and row['reset_check']['development_admitted'] and row['decision_check']['development_admitted']
        assert e['decision']['observation_manifest']['provenance']['boundary']=='after96'
        prefix=read(run/'prefixes'/f'origin{o}.json');assert [s['actual_action'][:7] for s in steps[:96]]==prefix['actions']
        if technical:
            assert len(steps)==128 and row['endpoint_check']['development_admitted']
            assert row['excluded_from_primary'] and row['completed_task_outcome'] is None and e['success'] is None and not e['completed']
            assert len(e['chunks'])==1
            assert len(task)==129 and task[0]['episode_action_index']==0 and not native_predicate(task[0])
            for i,(s,t) in enumerate(zip(steps,task[1:]),1):
                assert s['episode_action_index']==t['episode_action_index']==i and s['step']==e['initial_step']+i
                assert abs(s['sim_time']-e['initial_time']-i/20)<1e-8
                assert not s['success'] and not t['native_success'] and not native_predicate(t) and not s['done']
                assert len(s['actual_action'])==12 and s['actual_action'][7:]==[0.,0.,0.,0.,-1.]
        else:
            trace=validate_trace(steps,task,e['completed'],e['success'],e['initial_time'],e['initial_step'])
            assert row['trace_audit']==trace and row['success']==e['success'] and row['completed']
        count=96;checked=0
        for index,chunk in enumerate(e['chunks']):
            name=chunk['candidate'];m=bundle(run/'candidates'/name,'wmd.candidate.v1')
            if index==0:
                profile='5' if technical else '20';proposal=frozen['origins'][str(o)]['plans'][profile]
                assert name==proposal['candidate'] and m==proposal['manifest'] and chunk['requested_steps']==32
                source=prefix['decision_input_digest']
                if not technical:assert calls[name]['purpose']=='alternative';used.add(name)
            else:
                call=calls[name];assert not technical and call['purpose']=='continuation' and call['denoising_steps']==5
                assert call['session']==row['session'] and call['phase']==row['phase'] and name not in used
                obs=bundle(run/'observations'/call['observation'],'wmd.observation.v1');require_observation(obs,o,1,1,count)
                source=obs['digest'];assert chunk['requested_steps']==min(16,600-count);used.add(name)
            assert m['input_digest']==source and m['seed']==(195 if index==0 else row['continuation_seed'])
            assert m['runtime_profile'].get('joint_denoising_steps',5)==(20 if index==0 and not technical else 5)
            n=chunk['steps_executed'];assert 0<n<=chunk['requested_steps']
            assert chunk['steps']==steps[count:count+n] and chunk['candidate_digest']==m['digest']
            assert chunk['total_actions']==count+n and chunk['success']==steps[count+n-1]['success']
            if n<chunk['requested_steps']:assert chunk['success']
            if arrays:
                from .candidate_bundle import read_candidate
                data,_=read_candidate(run/'candidates'/name,source)
                assert data['actions'][:n].tolist()==[s['actual_action'][:7] for s in chunk['steps']]
                checked+=n
            count+=n;manifest=bundle(run/'observations'/chunk['observation'],'wmd.observation.v1')
            require_observation(manifest,o,1,1,count);assert manifest==chunk['observation_manifest']
        assert count==len(steps)
        if not technical:assert row['nominal32_receipt']==e['nominal32_receipt'] and row['nominal32_receipt'] is not None
        commands+=checked;details.append({'origin':o,'technical_only':technical,'sim_job':row['sim_job'],
            'actions':len(steps),'postdecision_source_commands_checked':checked,
            'success':None if technical else row['success']})
    assert used=={c for c,x in calls.items() if x['purpose']!='compatibility'}
    for o in ORIGINS:
        origin=r['origins'][str(o)];assert origin['default_regeneration_exact']
        compat=next(c for c in calls.values() if c['purpose']=='compatibility' and c['observation']==origin['anchor_observation'])
        assert compat['manifest']==origin['plans']['5']['manifest']
    return {'audited':True,'arrays_independently_checked':arrays,'summary':r['summary'],'model_calls':len(calls),
            'technical_endpoint_replays':4,'new_full_task_trials':12,'cached_baseline_trials':12,
            'postdecision_source_commands_checked':commands,'details':details,'source_commit':spec['source_commit']}

def audit(root,job):
    run=root/'outputs/coffee_sampling_2026-11-11/sampling-01';spec=read(run/'run.json');r=read(run/'result.json')
    assert read(root/'outputs/jobs'/job/'result.json')['state']=='succeeded'
    assert all(sha256_file(root/n)==h for n,h in spec['frozen_files'].items())
    source=root/'outputs/coffee_plan_comparison_2026-11-09/grasp-01/result.json'
    assert sha256_file(source)==spec['protocol']['source_result_sha256']
    original=read(source);baseline=read(run/'cached-baseline.json')['branches']
    assert baseline==[x for x in original['branches'] if x['arm']=='full32' and x['candidate_seed']==195]
    artifacts=root/'outputs/dgx_limits_2026-11-04';report=verify(run,artifacts)
    jobs={p['job'] for p in r['model_phases']}|{x['sim_job'] for x in r['branches']+r['technical_controls']}
    assert len(jobs)==21 and len(r['model_phases'])==5
    for worker in jobs:
        assert read(root/'outputs/jobs'/worker/'result.json')['state']=='succeeded'
        assert read(artifacts/worker/'provenance.json')['source_commit']==spec['source_commit']
    assert all(sum(c['phase']==phase['phase'] for c in r['model_calls'])<=100 for phase in r['model_phases'])
    size=0
    for row in r['branches']+r['technical_controls']:
        base=artifacts/row['sim_job'];episode=read(base/'episode.json');count=0
        for folder,ref in episode['references'].items():
            for name,f in ref['files'].items():
                path=base/folder/name;assert path.stat().st_size==f['bytes'] and sha256_file(path)==f['sha256']
                if 'uncompressed_sha256' in f:
                    h=hashlib.sha256();n=0
                    with gzip.open(path,'rb') as stream:
                        for block in iter(lambda:stream.read(1048576),b''):h.update(block);n+=len(block)
                    assert h.hexdigest()==f['uncompressed_sha256'] and n==f['uncompressed_bytes']
                count+=f['bytes']
        assert count==episode['reference_storage_bytes'];size+=count
    assert size==r['reference_storage_bytes'] and size<=4294967296
    report.update(worker_jobs_checked=21,reference_storage_bytes=size)
    return report

def export(root,job):
    run=root/'outputs/coffee_sampling_2026-11-11/sampling-01';dest=run/'exports';report=audit(root,job);dest.mkdir()
    publish(dest/'audit.json',report);r=read(run/'result.json')
    files=[(f,'sampling-01/'+str(f.relative_to(run))) for f in run.rglob('*')
           if f.is_file() and not f.is_relative_to(dest) and f.suffix not in ('.log',)]
    for row in r['branches']+r['technical_controls']:
        base=root/'outputs/dgx_limits_2026-11-04'/row['sim_job']
        for name in ('episode.json','steps.jsonl','task-trace.jsonl','provenance.json'):
            files.append((base/name,f'artifacts/{row["sim_job"]}/{name}'))
    files.append((dest/'audit.json','audits/coffee-sampling.json'))
    archive=dest/'evidence.tar.gz'
    with archive.open('xb') as stream,tarfile.open(fileobj=stream,mode='w:gz') as tar:
        for path,name in files:
            assert not path.is_symlink() and path.resolve().is_relative_to(root.resolve())
            tar.add(path,arcname=name,recursive=False)
    assert archive.stat().st_size<1073741824
    meta={'run_id':'sampling-01','archive':str(archive),'bytes':archive.stat().st_size,
          'sha256':sha256_file(archive),'protocol_sha256':read(run/'run.json')['protocol_sha256'],'audited':True}
    publish(dest/'manifest.json',meta);return meta
