"""Independent stdlib source-array/state audit and finite private export."""
import argparse,ast,gzip,hashlib,json,math,struct,subprocess,sys,tarfile
from pathlib import Path
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def actions(path):
    import zipfile
    with zipfile.ZipFile(path) as z:raw=z.read('actions.npy')
    assert raw[:6]==b'\x93NUMPY' and raw[6:8] in (b'\x01\x00',b'\x02\x00')
    width=2 if raw[6]==1 else 4;n=struct.unpack('<H' if width==2 else '<I',raw[8:8+width])[0]
    header=ast.literal_eval(raw[8+width:8+width+n].decode('latin1'));assert header['shape']==(32,7) and not header['fortran_order']
    dtype=header['descr'];assert dtype in ('<f8','<f4');flat=struct.unpack('<224'+('d' if dtype=='<f8' else 'f'),raw[8+width+n:])
    assert all(math.isfinite(v) for v in flat);return [list(flat[i:i+7]) for i in range(0,224,7)]
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')
def semantic_observation(path):
    import zipfile
    h=hashlib.sha256()
    with zipfile.ZipFile(path) as z:
        for n in sorted(z.namelist()):h.update(n.encode());h.update(z.read(n))
    return h.hexdigest()
def verify(root):
    sys.path.insert(0,str(root/'src'))
    from wmd.independent_cases import ORIGINS,PLANS,STREAMS,require_protocol,summarize
    from wmd.coffee_qualification import require_observation,validate_trace,native_predicate
    from wmd.comparison import admit_start
    from wmd.comparison_execution import bundle
    from wmd.coffee_sampling import legal_delta
    from wmd.pilot_rules import max_numeric_difference,without_images
    base=root/'outputs/independent_cases_2026-11-11';run=base/'indep-01';art=root/'outputs/dgx_limits_2026-11-04'
    r=read(run/'result.json');spec=read(run/'run.json');cfg=spec['protocol'];require_protocol(cfg)
    assert r['status']=='completed' and not r.get('cleanup_errors')
    assert r['summary']==json.loads(json.dumps(summarize(r['branches'],r['origins'])))
    assert len(r['branches'])==24 and {(x['origin'],x['plan_steps'],x['continuation_seed']) for x in r['branches']}=={(o,p,s) for o in ORIGINS for p in PLANS for s in STREAMS}
    a=read(base/'allocation.json');assert all(sha(root/n)==h for n,h in a['source_sha256'].items())
    assert all(sha(root/n)==h for n,h in a['prior_results_sha256'].items())
    calls={x['candidate']:x for x in r['model_calls']};assert len(calls)==len(r['model_calls'])<=752
    checked_commands=0;checked_prefixes=0;admissions=[];endpoints={};task_quality=[];distinct=[];reference_bytes=0;jobnames=set()
    for o in ORIGINS:
        info=r['origins'][str(o)];job=info['sim_job'];jobnames.add(job);ep=read(art/job/'episode.json');ss=lines(art/job/'steps.jsonl');tt=lines(art/job/'task-trace.jsonl')
        if not info['eligible']:
            validate_trace(ss,tt,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step']);continue
        prefix=read(run/'prefixes'/f'origin{o}.json');source=[]
        for name in prefix['source_chunks']:
            m=bundle(run/'candidates'/name,'wmd.candidate.v1');assert m==calls[name]['manifest']
            source+=actions(run/'candidates'/name/'candidate.npz')[:16]
        assert source==prefix['actions']==[s['actual_action'][:7] for s in ss] and len(source)==96
        assert len(tt)==97 and all(not s['success'] and not native_predicate(t) for s,t in zip(ss,tt[1:]))
        for i,s in enumerate(ss,1):assert s['step']==ep['initial_step']+i and abs(s['sim_time']-ep['initial_time']-i/20)<1e-8
        checked_prefixes+=96
        distinct.append({'origin':o,'initial_legal_array_sha256':semantic_observation(run/'observations'/prefix['initial_observation']/'observation.npz'),
                        'decision_legal_array_sha256':semantic_observation(run/'observations'/prefix['decision_observation']/'observation.npz'),
                        'initial_object_position':tt[0]['object_position'],'scene_xml_sha256':ep['scene']['uncompressed_sha256']})
    for row in r['branches']:
        if row['status']=='unavailable_prefix_success':continue
        assert row['status']=='finished' and row['valid_start'] and row['completed'] and type(row['success']) is bool
        o,p=row['origin'],row['plan_steps'];job=row['sim_job'];jobnames.add(job);path=art/job;ep=read(path/'episode.json');ss=lines(path/'steps.jsonl');tt=lines(path/'task-trace.jsonl')
        assert validate_trace(ss,tt,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step'])==row['trace_audit']
        prefix=read(run/'prefixes'/f'origin{o}.json');assert [s['actual_action'][:7] for s in ss[:96]]==prefix['actions']
        checked_commands+=96
        for folder,key,old,new in [('initial','reset_check',prefix['initial_observation'],ep['initial']['observation']),('decision','decision_check',prefix['decision_observation'],ep['decision']['observation'])]:
            delta=legal_delta(run/'observations'/old/'observation.npz',run/'observations'/new/'observation.npz')
            check=admit_start(*state(run/'references'/f'origin{o}'/folder),*state(path/folder),delta,cfg)
            assert check==row[key] and check['development_admitted'];admissions.append({'job':job,'boundary':folder,**check})
        count=96
        for i,ch in enumerate(ep['chunks']):
            name=ch['candidate'];m=bundle(run/'candidates'/name,'wmd.candidate.v1');n=ch['steps_executed']
            assert ch['steps']==ss[count:count+n] and n>0 and ch['total_actions']==count+n
            assert ch['requested_steps']==(32 if i==0 else min(16,600-count))
            if i==0:assert m==r['origins'][str(o)]['plans'][str(p)]['manifest'] and m['seed']==195
            else:assert calls[name]['purpose']=='continuation' and m['seed']==row['continuation_seed'] and calls[name]['session']==job
            assert m['runtime_profile'].get('joint_denoising_steps',5)==(p if i==0 else 5)
            assert actions(run/'candidates'/name/'candidate.npz')[:n]==[s['actual_action'][:7] for s in ch['steps']]
            checked_commands+=n;count+=n
            om=bundle(run/'observations'/ch['observation'],'wmd.observation.v1');require_observation(om,o,1,1,count);assert om==ch['observation_manifest']
            if n<ch['requested_steps']:assert ch['success']
        assert count==len(ss)==row['actions'] and row['success']==ep['success'] and row['nominal32_receipt']==ep['nominal32_receipt']
        if ep['nominal32_receipt'] is not None:endpoints[o,p,row['repeat']]=(state(path/'afterfirst'),ep['nominal32_receipt']['observation'])
        def gravity(q):
            w,x,y,z=q;n=math.sqrt(sum(v*v for v in q));w,x,y,z=[v/n for v in q]
            return [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]
        aa,bb=[gravity(t['object_quaternion_wxyz']) for t in (tt[0],tt[-1])]
        nominal=tt[128] if len(tt)>128 else None
        task_quality.append({'origin':o,'plan_steps':p,'repeat':row['repeat'],'native_success':row['success'],
             'terminal_tilt_degrees_relative_initial':math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(aa,bb)))))),
             'first_both_finger_contact_proxy_action':next((x['episode_action_index'] for x in tt if x['both_finger_contact_proxy']),None),
             'both_finger_contact_proxy_at128':nominal['both_finger_contact_proxy'] if nominal else None,
             'object_height_change_at128_m':nominal['object_position'][2]-tt[0]['object_position'][2] if nominal else None,
             'peak_object_height_change_m':max(x['object_position'][2] for x in tt)-tt[0]['object_position'][2]})
    repeats=[]
    for o in ORIGINS:
        for p in PLANS:
            if (o,p,0) not in endpoints:continue
            ref,name=endpoints[o,p,0]
            for repeat in (1,2):
                if (o,p,repeat) not in endpoints:continue
                cur,other=endpoints[o,p,repeat];delta=legal_delta(run/'observations'/name/'observation.npz',run/'observations'/other/'observation.npz')
                repeats.append({'origin':o,'plan_steps':p,'repeat':repeat,'physics_max_abs':max_numeric_difference(ref[1],cur[1]),
                    'nonimage_exact':without_images(ref[0])==without_images(cur[0]),'raw_image_delta':delta})
    for job in jobnames:
        ep=read(art/job/'episode.json');count=0
        refs=ep['references']
        if isinstance(refs,list):items=[(art/job/f['file'],f) for ref in refs for f in ref['files']]
        else:items=[(art/job/folder/n,f) for folder,ref in refs.items() for n,f in ref['files'].items()]
        for path,f in items:
            assert path.stat().st_size==f['bytes'] and sha(path)==f['sha256'];count+=f['bytes']
            if 'uncompressed_sha256' in f:
                raw=gzip.open(path,'rb').read();assert len(raw)==f['uncompressed_bytes'] and hashlib.sha256(raw).hexdigest()==f['uncompressed_sha256']
        assert count==ep['reference_storage_bytes'];reference_bytes+=count
    assert reference_bytes==r['reference_storage_bytes']<=cfg['reference_storage_maximum_bytes']
    old_arrays=set();old=root/'outputs/coffee_sampling_2026-11-11/sampling-01'
    for o in (210,211,212,213):
        pp=read(old/'prefixes'/f'origin{o}.json')
        for n in (pp['initial_observation'],pp['decision_observation']):old_arrays.add(semantic_observation(old/'observations'/n/'observation.npz'))
    for row in distinct:row['matches_an_old_initial_or_decision_array']=row['initial_legal_array_sha256'] in old_arrays or row['decision_legal_array_sha256'] in old_arrays
    jobnames|={x['job'] for x in r['model_phases']}
    for n in ('setup','preprocess','e218','e219','e220','e221','coordinator'):
        if (root/'outputs/jobs'/f'independent01-{n}'/'job.json').exists():jobnames.add(f'independent01-{n}')
    jobs={n:read(root/'outputs/jobs'/n/'result.json') for n in sorted(jobnames)};assert all(x['state']=='succeeded' for x in jobs.values())
    provenance={}
    for n in sorted(jobnames):
        if n.startswith('ic01-'):path=art/n/'provenance.json'
        elif n=='independent01-coordinator':continue
        else:path=base/n.removeprefix('independent01-')/'provenance.json'
        pp=read(path);assert pp['source_commit']==spec['source_commit']
        if pp['gpu_before'] is not None:
            uuid,used,util=[x.strip() for x in pp['gpu_before'].split(',')]
            assert int(used)<=512 and int(util)==0 and uuid not in read(root/'configs/dgx-exclusions.json')['excluded_gpu_uuids']
        provenance[n]={'source_commit':pp['source_commit'],'gpu_before':pp['gpu_before'],'provenance_sha256':sha(path),
             'sif_sha256':pp.get('sif_sha256',pp.get('sif',{}).get('sif_sha256')),'model_deployment':pp.get('model_deployment')}
    stages=[base/n for n in ('setup','e218','e219','e220','e221')];generation_calls=len(calls)+sum(len(list(x.glob('request*.json'))) for x in stages)
    assert generation_calls<=857
    model_jobs={x['job'] for x in r['model_phases']}|{n for n in jobs if n.startswith('independent01-') and n not in ('independent01-preprocess','independent01-coordinator')}
    model_seconds=sum(jobs[n]['elapsed_seconds'] for n in model_jobs);assert model_seconds<=cfg['total_model_gpu_job_seconds_maximum']
    gpus=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True)
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    selected=[x for x in gpus.splitlines() if int(x.split(',')[0]) in (1,2)]
    assert len(selected)==2
    idle=all(int(x.split(',')[2])<=512 and int(x.split(',')[3])==0 and x.split(',')[1].strip() not in apps for x in selected)
    return {'audited':True,'source_commit':spec['source_commit'],'source_array_commands_checked':checked_commands,'unique_prefix_commands_checked':checked_prefixes,
         'recomputed_admissions':admissions,'endpoint_repeatability':repeats,'reference_storage_bytes':reference_bytes,'origin_distinctness':distinct,
         'unique_initial_legal_arrays':len({d['initial_legal_array_sha256'] for d in distinct}),'unique_decision_legal_arrays':len({d['decision_legal_array_sha256'] for d in distinct}),
         'terminal_quality_diagnostic_only':task_quality,'collection_calls':len(calls),'all_generation_calls':generation_calls,'model_gpu_job_seconds':model_seconds,
         'all_jobs_terminal':True,'jobs':jobs,'worker_provenance':provenance,'selected_gpus_idle':idle,'selected_gpus':selected,'prior_results_sha256_unchanged':a['prior_results_sha256'],
         'legacy_driver_scope_note':'dgx_run legacy scope text falls through for the new flag; run.json frozen protocol, argv and dedicated provenance/job identities are authoritative. No numeric/action behavior changed.'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('/raid/users_data/nsassy/World-Model-Decisions'));p.add_argument('--export',action='store_true');a=p.parse_args()
    r=verify(a.root);base=a.root/'outputs/independent_cases_2026-11-11';dest=base/'export-01';dest.mkdir()
    (dest/'audit.json').write_text(json.dumps(r,indent=2)+'\n')
    if a.export:
        files=[]
        for folder in ('indep-01','setup','preprocess','e218','e219','e220','e221'):
            for f in (base/folder).rglob('*'):
                if f.is_file() and f.suffix not in ('.log',):files.append((f,folder+'/'+str(f.relative_to(base/folder))))
        for n in ('allocation.json','coordinator-result.json'):files.append((base/n,n))
        run=read(base/'indep-01/result.json');simjobs={x['sim_job'] for x in run['origins'].values()}|{x['sim_job'] for x in run['branches'] if x['status']=='finished'}
        for job in simjobs:
            path=a.root/'outputs/dgx_limits_2026-11-04'/job
            for f in path.rglob('*'):
                if f.is_file():files.append((f,'artifacts/'+job+'/'+str(f.relative_to(path))))
        for phase in run['model_phases']:
            job=phase['job'];path=a.root/'outputs/dgx_limits_2026-11-04'/job/'provenance.json';files.append((path,'artifacts/'+job+'/provenance.json'))
        files.append((dest/'audit.json','audit.json'))
        archive=dest/'evidence.tar.gz'
        with archive.open('xb') as stream,tarfile.open(fileobj=stream,mode='w:gz') as tar:
            for f,n in files:assert not f.is_symlink() and f.resolve().is_relative_to(a.root.resolve());tar.add(f,arcname=n,recursive=False)
        assert archive.stat().st_size<2147483648
        manifest={'bytes':archive.stat().st_size,'sha256':sha(archive),'archive':str(archive),'audited':True}
        (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest))
    else:print(json.dumps(r,indent=2))
if __name__=='__main__':main()
