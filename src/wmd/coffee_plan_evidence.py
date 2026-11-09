"""Read-only full-plan/control audit; NumPy is used only for the local array check."""
import gzip
import hashlib
import json
from pathlib import Path
import tarfile

from .assets import sha256_file
from .coffee_plans import ORIGINS, require_protocol, slots, step_contract, summarize, validate_prefix
from .coffee_qualification import require_observation, validate_trace
from .comparison import admit_start
from .comparison_execution import bundle
from .pilot_exchange import label, publish


def read(p):
    return json.loads(Path(p).read_text())


def lines(p):
    return [json.loads(s) for s in p.read_text().splitlines()]


def state(base):
    return read(base/'initial-nonimage-state.json'), read(base/'initial-physics.json')


def image_delta(old, current):
    import numpy as np
    from .observation_bundle import IMAGES, KEYS
    d={k:np.abs(old[k].astype(np.int16)-current[k].astype(np.int16)) for k in IMAGES}
    return {'max_abs':max(int(v.max()) for v in d.values()),'changed_channels':sum(int(np.count_nonzero(v)) for v in d.values()),
            'proprio_exact':all(np.array_equal(old[k],current[k]) for k in KEYS if k not in IMAGES),
            'views_distinct':all(not np.array_equal(current[a],current[b]) for i,a in enumerate(IMAGES) for b in IMAGES[i+1:])}


def verify(run, artifacts, arrays=False):
    spec,result=read(run/'run.json'),read(run/'result.json'); p=spec['protocol']; require_protocol(p)
    rows=result['branches']; key=lambda r:(r['origin'],r['arm'],r['candidate_seed'],r['continuation_seed'])
    if (result['status']!='completed' or result.get('cleanup_errors') or len(rows)!=48 or
            len({key(r) for r in rows})!=48 or {key(r) for r in rows}!={key(r) for r in slots()} or
            any(r['status']!='finished' for r in rows) or len(result['model_calls'])>1460):
        raise ValueError('Incomplete or changed48-slot allocation')
    calls={c['candidate']:c for c in result['model_calls']}
    if len(calls)!=len(result['model_calls']):raise ValueError('Duplicate model query')
    used=set(); output=[]; prefix_arrays=0
    for o in ORIGINS:
        prefix=read(run/'prefixes'/f'origin{o}.json'); actions=validate_prefix(prefix,o)
        anchor=bundle(run/'observations'/prefix['decision_observation'],'wmd.observation.v1')
        require_observation(anchor,o,1,1,96)
        if anchor['digest']!=prefix['decision_input_digest']:raise ValueError('Source prefix/anchor identity failed')
        origin=result['origins'][str(o)]
        for c,proposal in origin['proposals'].items():
            m=bundle(run/'candidates'/proposal['candidate'],'wmd.candidate.v1')
            if proposal['manifest']!=m or m['seed']!=int(c) or m['input_digest']!=anchor['digest']:
                raise ValueError('Joint proposal source identity failed')
            if int(c)!=195:
                if proposal!= {k:v for k,v in calls[proposal['candidate']].items() if k not in {'phase','session','observation'}}:
                    raise ValueError('Alternative proposal query record differs')
                used.add(proposal['candidate'])
        if arrays:
            from .candidate_bundle import read_candidate
            for i,name in enumerate(prefix['source_chunks']):
                m=read(run/'prefix_candidates'/name/'manifest.json')
                data,_=read_candidate(run/'prefix_candidates'/name,m['input_digest'])
                if m['seed']!=195 or data['actions'][:16].tolist()!=actions[i*16:(i+1)*16]:
                    raise ValueError('Frozen prefix differs from source arrays')
                prefix_arrays+=16
    for row in rows:
        o,arm,c,stream=[row[k] for k in ['origin','arm','candidate_seed','continuation_seed']]
        base=artifacts/label(row['sim_job']); e=read(base/'episode.json')
        ready=read(run/f'{row["session"]}-ready.json')
        initial=admit_start(*state(run/'references'/f'origin{o}'/'initial'),*state(base/'initial'),ready['initial_image_comparison'],p)
        decision={'development_admitted':False,'reason':'decision state unavailable'}
        if ready['total_actions']==96 and not ready['success']:
            decision=admit_start(*state(run/'references'/f'origin{o}'/'decision'),*state(base/'decision'),ready['image_comparison'],p)
        valid=initial['development_admitted'] and decision['development_admitted']
        if initial!=row['reset_check'] or decision!=row['decision_check'] or valid!=row['valid_start']:
            raise ValueError('Replay admission changed')
        for name,n in [('initial',0),('decision',ready['total_actions'])]:
            obs=e[name]; m=bundle(run/'observations'/obs['observation'],'wmd.observation.v1')
            require_observation(m,o,1,1,n)
            if m!=obs['observation_manifest']:raise ValueError('Saved reset/decision input changed')
            if arrays:
                from .observation_bundle import read_bundle
                old_name=result['origins'][str(o)]['initial_observation' if name=='initial' else 'anchor_observation']
                old,_=read_bundle(run/'observations'/old_name); current,_=read_bundle(run/'observations'/obs['observation'])
                expected=ready['initial_image_comparison' if name=='initial' else 'image_comparison']
                if n in [0,96] and image_delta(old,current)!=expected:raise ValueError('Independently recomputed admission RGB differs')
        steps,task=lines(base/'steps.jsonl'),lines(base/'task-trace.jsonl')
        prefix=validate_prefix(read(run/'prefixes'/f'origin{o}.json'),o)
        if (row['actions']!=len(steps) or e['actions_executed']!=len(steps) or
                [s['actual_action'][:7] for s in steps[:96]]!=prefix[:min(96,len(steps))] or
                any(s['command_kind']!='prefix' for s in steps[:96])):
            raise ValueError('Actual prefix/trace inventory differs')
        if valid:
            trace=validate_trace(steps,task,e['completed'],e['success'],e['initial_time'],e['initial_step'])
            if trace!=row['trace_audit'] or row['success']!=e['success'] or row['completed']!=e['completed']:
                raise ValueError('Outcome/trace audit differs')
        elif row['success'] is not None or row['completed'] or e['chunks']:
            raise ValueError('Invalid reconstruction cannot receive an outcome')
        count=96; current=e['decision']['observation_manifest']; checked=0
        proposal=result['origins'][str(o)]['proposals'][str(c)]
        for i,chunk in enumerate(e['chunks']):
            name=chunk['candidate']; m=bundle(run/'candidates'/name,'wmd.candidate.v1')
            if i==0:
                if name!=proposal['candidate'] or m!=proposal['manifest']:raise ValueError('Wrong frozen first plan')
            else:
                call=calls[name]
                if (call['phase']!=row['phase'] or call['session']!=row['session'] or call['manifest']!=m or
                        call['observation']!=e['chunks'][i-1]['observation'] or m['seed']!=stream):
                    raise ValueError('Continuation query conditioning differs')
                used.add(name)
            cmd={'kind':'step','candidate':name,'candidate_input_digest':m['input_digest'],
                 'current_input_digest':current['digest'],'steps':chunk['requested_steps']}
            requested,source=step_contract(cmd,count,i>0,arm,current['digest'],result['origins'][str(o)]['anchor_manifest']['digest'])
            n=chunk['steps_executed']
            if (not 0<n<=requested or (n<requested and not chunk['success']) or chunk['steps']!=steps[count:count+n] or
                    chunk['total_actions']!=count+n or chunk['candidate_digest']!=m['digest'] or
                    chunk['success']!=steps[count+n-1]['success'] or
                    chunk['terminal']!=(chunk['success'] or count+n==600) or (chunk['terminal'] and count+n!=len(steps)) or
                    any(s['command_kind']!=('candidate' if i==0 else 'continuation') for s in chunk['steps'])):
                raise ValueError('Candidate receipt/action contract failed')
            if arrays:
                data,_=read_candidate(run/'candidates'/name,source)
                if data['actions'][:n].tolist()!=[s['actual_action'][:7] for s in chunk['steps']]:
                    raise ValueError('Actual postdecision commands differ from source arrays')
                checked+=n
            count+=n; current=bundle(run/'observations'/chunk['observation'],'wmd.observation.v1')
            require_observation(current,o,1,1,count)
            if current!=chunk['observation_manifest']:raise ValueError('Current observation changed')
            if arrays:read_bundle(run/'observations'/chunk['observation'])
        if valid and count!=len(steps):raise ValueError('Incomplete postdecision trace')
        nominal=e['chunks'][0] if valid and e['chunks'] and arm=='full32' and e['chunks'][0]['steps_executed']==32 else None
        if e['nominal32_receipt']!=nominal or row['nominal32_receipt']!=nominal:
            raise ValueError('Nominal32 availability mislabeled')
        endpoint=None
        if nominal:
            t=task[128]
            endpoint={'height_above_initial_m':t['object_position'][2]-task[0]['object_position'][2],
                      **{k:t[k] for k in ['both_finger_contact_proxy','counter_contact','target_xy_distance','gripper_object_distance']}}
        output.append({'origin':o,'arm':arm,'candidate_seed':c,'continuation_seed':stream,'repeat':row['repeat'],
                       'valid_start':valid,'success':row['success'],'actions':len(steps),'array_commands_checked':checked,
                       'nominal32_available':nominal is not None,'endpoint_private_diagnostics':endpoint})
    if used!=set(calls) or sum(c['session'] is None for c in result['model_calls'])!=8:
        raise ValueError('Missing/unused/extra candidate query')
    summary=summarize(rows,result['origins'])
    if summary!=result['summary']:raise ValueError('Outcome summary changed')
    return {'audited':True,'arrays_independently_checked':arrays,'branches':output,'summary':summary,
            'model_calls':len(calls),'unique_prefix_array_commands_checked':prefix_arrays,
            'frozen_prefix_replay_commands_checked':sum(min(96,r['actions']) for r in output),
            'postdecision_array_commands_checked':sum(r['array_commands_checked'] for r in output),
            'nominal32_available':sum(r['nominal32_available'] for r in output),'source_commit':spec['source_commit']}


def audit(root,run_id,job):
    run=root/'outputs/coffee_plan_comparison_2026-11-09'/label(run_id)
    spec,result=read(run/'run.json'),read(run/'result.json')
    if (read(root/'outputs/jobs'/label(job)/'result.json')['state']!='succeeded' or
            any(sha256_file(root/f)!=h for f,h in spec['frozen_files'].items())):
        raise ValueError('Coordinator terminal or frozen-file audit failed')
    artifacts=root/'outputs/dgx_limits_2026-11-04'; report=verify(run,artifacts)
    jobs=set(); storage=0
    for phase in result['model_phases']:
        if sum(c['phase']==phase['phase'] for c in result['model_calls'])>100:raise ValueError('Phase query cap exceeded')
        jobs.add(phase['job'])
    for row in result['branches']:
        jobs.add(row['sim_job']);base=artifacts/row['sim_job']; e=read(base/'episode.json');size=0
        for folder,ref in e['references'].items():
            for name,f in ref['files'].items():
                path=base/folder/name
                if path.is_symlink() or not path.resolve().is_relative_to(base.resolve()) or sha256_file(path)!=f['sha256'] or path.stat().st_size!=f['bytes']:
                    raise ValueError('Private snapshot identity failed')
                if 'uncompressed_sha256' in f:
                    h=hashlib.sha256();n=0
                    with gzip.open(path,'rb') as stream:
                        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block);n+=len(block)
                    if h.hexdigest()!=f['uncompressed_sha256'] or n!=f['uncompressed_bytes']:raise ValueError('Snapshot compression round trip failed')
                size+=f['bytes']
        if size!=e['reference_storage_bytes'] or size>12884901888//48:raise ValueError('Reference storage cap mismatch')
        storage+=size
    if len(jobs)!=64:raise ValueError('Worker inventory changed')
    for job in jobs:
        if (read(root/'outputs/jobs'/job/'result.json')['state']!='succeeded' or
                read(artifacts/job/'provenance.json')['source_commit']!=spec['source_commit']):
            raise ValueError('Worker terminal/source audit failed')
    report.update(worker_jobs_checked=len(jobs),reference_storage_bytes=storage)
    return report


def export(root,run_id,job):
    run_id=label(run_id);run=root/'outputs/coffee_plan_comparison_2026-11-09'/run_id;dest=run/'exports'
    if (dest/'manifest.json').is_file():return read(dest/'manifest.json')
    report=audit(root,run_id,job);dest.mkdir(exist_ok=False);publish(dest/'audit.json',report)
    files=[(run/name,f'{run_id}/{name}') for name in ['run.json','result.json','sources.json','events.jsonl']]
    files += [(p,f'{run_id}/{p.name}') for p in run.glob('*-ready.json')]
    for folder in ['observations','candidates','prefixes','prefix_candidates']:
        files += [(p,f'{run_id}/{p.relative_to(run)}') for p in (run/folder).rglob('*') if p.is_file()]
    for p in (run/'references').rglob('*.json'):files.append((p,f'{run_id}/{p.relative_to(run)}'))
    for row in read(run/'result.json')['branches']:
        base=root/'outputs/dgx_limits_2026-11-04'/row['sim_job']
        for name in ['episode.json','steps.jsonl','task-trace.jsonl']:
            files.append((base/name,f'artifacts/{row["sim_job"]}/{name}'))
        for folder in ['initial','decision','afterfirst','terminal']:
            if (base/folder).is_dir():
                for p in (base/folder).glob('*.json'):files.append((p,f'artifacts/{row["sim_job"]}/{folder}/{p.name}'))
    files.append((dest/'audit.json','audits/coffee-plans.json'))
    archive=dest/'evidence.tar.gz'
    with archive.open('xb') as stream,tarfile.open(fileobj=stream,mode='w:gz') as tar:
        for path,relative in files:
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):raise ValueError('Unsafe export path')
            tar.add(path,arcname=relative,recursive=False)
    meta={'run_id':run_id,'archive':str(archive),'bytes':archive.stat().st_size,'sha256':sha256_file(archive),
          'protocol_sha256':read(run/'run.json')['protocol_sha256'],'audited':True}
    publish(dest/'manifest.json',meta);return meta


def audit_arrays(mirror,run_id):
    result=verify(mirror/label(run_id),mirror/'artifacts',True)
    remote=read(mirror/'audits/coffee-plans.json')
    if not remote['audited'] or result['summary']!=remote['summary'] or result['model_calls']!=remote['model_calls']:
        raise ValueError('Independent array/outcome audit disagrees')
    result['remote_audit_sha256']=sha256_file(mirror/'audits/coffee-plans.json')
    return result
