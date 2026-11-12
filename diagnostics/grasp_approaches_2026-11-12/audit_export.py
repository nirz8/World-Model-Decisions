"""Independent stdlib command/replay/native-outcome audit and private export."""
import argparse,ast,gzip,hashlib,json,math,struct,subprocess,sys,tarfile,zipfile
from datetime import datetime
from pathlib import Path
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def actions(path,name='actions.npy'):
    with zipfile.ZipFile(path) as z:raw=z.read(name)
    assert raw[:6]==b'\x93NUMPY' and raw[6:8] in (b'\x01\x00',b'\x02\x00')
    width=2 if raw[6]==1 else 4;n=struct.unpack('<H' if width==2 else '<I',raw[8:8+width])[0];header=ast.literal_eval(raw[8+width:8+width+n].decode('latin1'))
    assert header['shape']==(32,7) and not header['fortran_order'];dtype=header['descr'];assert dtype in ('<f8','<f4')
    flat=struct.unpack('<224'+('d' if dtype=='<f8' else 'f'),raw[8+width+n:]);assert all(math.isfinite(v) for v in flat)
    return [list(flat[i:i+7]) for i in range(0,224,7)]
def state(p):
    with gzip.open(p/'initial-private-state.json.gz','rt') as f:s=json.load(f)
    return s,read(p/'initial-physics.json')
def recipe(a,p):
    b=[list(row) for row in a]
    if p!='base':
        for i in range(32):b[i][6]=-1. if i<4 else a[i-4][6]
    if p in ('side_minus','side_plus'):
        for i in range(8):b[i][1]+=-.08 if p=='side_minus' else .08
    return b
def verify(root):
    sys.path.insert(0,str(root/'src'))
    from wmd.grasp_approaches import ORIGINS,PLANS,NEW_PLANS,STREAMS,require_protocol,summarize,validate_prefix
    from wmd.coffee_qualification import validate_trace,native_predicate,require_observation
    from wmd.comparison import admit_start
    from wmd.comparison_execution import bundle
    from wmd.coffee_sampling import legal_delta
    from wmd.pilot_rules import max_numeric_difference,without_images
    base=root/'outputs/grasp_approaches_2026-11-12';run=base/'grasp-01';art=root/'outputs/dgx_limits_2026-11-04'
    r=read(run/'result.json');spec=read(run/'run.json');p=spec['protocol'];require_protocol(p);allocation=read(base/'allocation.json')
    assert r['status']=='completed' and not r.get('cleanup_errors') and read(base/'coordinator-result.json')['status']=='completed'
    assert r['summary']==json.loads(json.dumps(summarize(r['new_branches'],r['baseline'])))
    assert len(r['new_branches'])==36 and {(x['origin'],x['plan'],x['continuation_seed']) for x in r['new_branches']}=={(o,pl,s) for o in ORIGINS for pl in NEW_PLANS for s in STREAMS}
    assert len(r['baseline'])==12 and len(r['controls'])==4
    assert all(sha(root/n)==h for n,h in allocation['source_sha256'].items())
    assert all(sha(root/n)==h for n,h in allocation['prior_results_sha256'].items())
    assert all(sha(base/n)==h for n,h in spec['prepared_sha256'].items())
    assert all(sha(base/'source-input'/n)==h for n,h in allocation['source_input_sha256'].items())
    calls={x['candidate']:x for x in r['model_calls']};assert len(calls)==len(r['model_calls'])<=1080
    source=root/p['source_run'];old=read(source/'result.json');oldcalls={x['candidate']:x for x in old['model_calls']}
    checked=0;cached_checked=0;prefix_checked=0;admissions=[];endpoints={};qualities=[];jobnames=set();reference_bytes=0;interventions=[]
    for o in ORIGINS:
        prefix=read(run/'prefixes'/f'origin{o}.json');validate_prefix(prefix,o);decoded=[]
        for name in prefix['source_chunks']:decoded+=actions(run/'candidates'/name/'candidate.npz')[:16]
        assert decoded==prefix['actions'];prefix_checked+=96
        prep=read(base/f'prepare-e{o}/completed.json');assert prep['generation_calls']==25 and prep['exact_base_regeneration'] and prep['codec_repeat_exact'] and prep['codec_prefix_check']
        original=actions(source/'candidates'/old['origins'][str(o)]['plans']['5']['candidate']/'candidate.npz')
        for pl in PLANS:
            d=prep['plans'][pl];manifest=bundle(run/'candidates'/d['candidate'],'wmd.candidate.v1');assert manifest==d['manifest']
            actual=actions(run/'candidates'/d['candidate']/'candidate.npz');intended=recipe(original,pl)
            assert actual==actions(base/f'prepare-e{o}'/d['conditioned']['file'])
            assert intended==actions(base/f'prepare-e{o}'/d['conditioned']['file'],'desired_actions.npy')
            error=max(abs(x-y) for a,b in zip(actual,intended) for x,y in zip(a,b));assert error<=1e-6
            if pl=='base':assert actual==original
            assert manifest['runtime_profile']['proposal_intervention']==pl and manifest['seed']==195
            assert manifest['value']==sum(x['value'] for x in d['scores'])/3
            interventions.append({'origin':o,'plan':pl,'action_roundtrip_max_abs':error,'physical_source_array_sha256':manifest['sha256']})
    def row_audit(row,cached=False,control=False):
        nonlocal checked,cached_checked,reference_bytes
        o,pl,job=row['origin'],row['plan'],row['sim_job'];path=art/job;ep=read(path/'episode.json');ss=lines(path/'steps.jsonl');tt=lines(path/'task-trace.jsonl')
        prefix=read(run/'prefixes'/f'origin{o}.json');assert [s['actual_action'][:7] for s in ss[:96]]==prefix['actions']
        assert all(s['actual_action'][7:]==[0.,0.,0.,0.,-1.] for s in ss)
        for i,s in enumerate(ss,1):assert s['step']==ep['initial_step']+i and abs(s['sim_time']-ep['initial_time']-i/20)<1e-8
        if not control:
            audit=validate_trace(ss,tt,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step']);assert audit==row['trace_audit']
            assert row['completed'] and row['valid_start'] and row['success']==ep['success'] and type(row['success']) is bool
        else:
            assert len(ss)==128 and len(ep['chunks'])==1 and not ep['completed'] and ep['success'] is None
            assert len(tt)==129 and not any(native_predicate(x) for x in tt)
        count=96;parent=source if cached else run;current=bundle(parent/'observations'/ep['decision']['observation'],'wmd.observation.v1')
        for i,ch in enumerate(ep['chunks']):
            name=ch['candidate'];m=bundle(parent/'candidates'/name,'wmd.candidate.v1');n=ch['steps_executed']
            assert ch['steps']==ss[count:count+n] and n>0 and ch['total_actions']==count+n
            assert ch['requested_steps']==(32 if i==0 else min(16,600-count))
            if i==0:
                if cached:assert m==old['origins'][str(o)]['plans']['5']['manifest']
                else:assert m==r['origins'][str(o)]['plans'][pl]['manifest']
                assert m['seed']==195
                assert m['input_digest']==prefix['decision_input_digest']
            else:
                recorded=(oldcalls if cached else calls)[name];assert recorded['purpose']=='continuation' and recorded['session']==job
                assert m['seed']==row['continuation_seed'] and m['runtime_profile'].get('joint_denoising_steps',5)==5
                assert m['input_digest']==current['digest']
            assert actions(parent/'candidates'/name/'candidate.npz')[:n]==[s['actual_action'][:7] for s in ch['steps']]
            count+=n
            current=bundle(parent/'observations'/ch['observation'],'wmd.observation.v1');require_observation(current,o,1,1,count);assert current==ch['observation_manifest']
            if n<ch['requested_steps']:assert ch['success']
        assert count==len(ss)==row['actions']
        if cached:cached_checked+=count
        else:
            checked+=count;jobnames.add(job)
            for folder,key,oldname,newname in [('initial','reset_check',prefix['initial_observation'],ep['initial']['observation']),('decision','decision_check',prefix['decision_observation'],ep['decision']['observation'])]:
                delta=legal_delta(run/'observations'/oldname/'observation.npz',run/'observations'/newname/'observation.npz')
                check=admit_start(*state(run/'references'/f'origin{o}'/folder),*state(path/folder),delta,p);assert check==row[key] and check['development_admitted'];admissions.append({'job':job,'boundary':folder,**check})
            total=0
            for folder,ref in ep['references'].items():
                for name,f in ref['files'].items():
                    file=path/folder/name;assert file.stat().st_size==f['bytes'] and sha(file)==f['sha256'];total+=f['bytes']
                    if 'uncompressed_sha256' in f:
                        raw=gzip.open(file,'rb').read();assert len(raw)==f['uncompressed_bytes'] and hashlib.sha256(raw).hexdigest()==f['uncompressed_sha256']
            assert total==ep['reference_storage_bytes'];reference_bytes+=total
        if ep['nominal32_receipt'] is not None:endpoints[o,pl,row['repeat']]=(state(path/'afterfirst'),parent/'observations'/ep['nominal32_receipt']['observation']/'observation.npz')
        nominal=tt[128] if len(tt)>128 else None
        def gravity(q):
            w,x,y,z=q;n=math.sqrt(sum(v*v for v in q));w,x,y,z=[v/n for v in q];return [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]
        aa,bb=[gravity(t['object_quaternion_wxyz']) for t in (tt[0],tt[-1])]
        qualities.append({'origin':o,'plan':pl,'repeat':row['repeat'],'cached':cached,'control_only':control,'native_success':ep['success'],
            'terminal_tilt_degrees_relative_initial':math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(aa,bb)))))),
            'both_finger_contact_proxy_at128':nominal['both_finger_contact_proxy'] if nominal else None,
            'height_change_at128_m':nominal['object_position'][2]-tt[0]['object_position'][2] if nominal else None,
            'first_contact_proxy_action':next((t['episode_action_index'] for t in tt if t['both_finger_contact_proxy']),None),
            'peak_height_change_m':max(t['object_position'][2] for t in tt)-tt[0]['object_position'][2],
            'hand_path_97_128': [t['gripper_site_position'] for t in tt[97:129]]})
    for row in r['baseline']:row_audit(row,True)
    for row in r['controls']:
        old_endpoint=endpoints[row['origin'],'base',0];row_audit(row,False,True);new_endpoint=endpoints[row['origin'],'base',0]
        check=admit_start(*old_endpoint[0],*new_endpoint[0],legal_delta(old_endpoint[1],new_endpoint[1]),p)
        assert check==row['endpoint_check'] and check['development_admitted'];admissions.append({'job':row['sim_job'],'boundary':'baseline128',**check})
    for row in r['new_branches']:row_audit(row)
    base_paths={o:next(x['hand_path_97_128'] for x in qualities if x['origin']==o and x['plan']=='base' and x['repeat']==0 and x['cached']) for o in ORIGINS}
    late_paths={o:next(x['hand_path_97_128'] for x in qualities if x['origin']==o and x['plan']=='late4' and x['repeat']==0) for o in ORIGINS}
    for q in qualities:
        path=q.pop('hand_path_97_128')
        for name,refs in [('base',base_paths),('late4',late_paths)]:
            ref=refs[q['origin']];q[f'max_hand_path_delta_vs_{name}_97_128_m']=max(math.dist(a,b) for a,b in zip(path,ref)) if len(path)==len(ref)==32 else None
    assert reference_bytes==r['reference_storage_bytes']<=p['reference_storage_maximum_bytes']
    repeats=[]
    for o in ORIGINS:
        for pl in NEW_PLANS:
            if (o,pl,0) not in endpoints:continue
            a,pa=endpoints[o,pl,0]
            for repeat in (1,2):
                if (o,pl,repeat) not in endpoints:continue
                b,pb=endpoints[o,pl,repeat];delta=legal_delta(pa,pb);admission=admit_start(*a,*b,delta,p);assert admission['development_admitted']
                repeats.append({'origin':o,'plan':pl,'repeat':repeat,'physics_max_abs':max_numeric_difference(a[1],b[1]),'nonimage_exact':without_images(a[0])==without_images(b[0]),'raw_image_delta':delta,'development_admitted':True})
    jobnames|={x['job'] for x in r['model_phases']}
    for n in ['preflight','preprocess','coordinator']+[f'{s}-e{o}' for s in ('prepare','post') for o in ORIGINS]:
        if (root/'outputs/jobs'/f'grasp01-{n}'/'job.json').exists():jobnames.add(f'grasp01-{n}')
    jobs={n:read(root/'outputs/jobs'/n/'result.json') for n in sorted(jobnames)};assert all(x['state']=='succeeded' for x in jobs.values())
    job_specs={n:read(root/'outputs/jobs'/n/'job.json') for n in jobnames}
    assert all(x['git_commit']==spec['source_commit'] and x['git_status']=='' for x in job_specs.values())
    assert len([n for n in jobnames if n.startswith('ga01-') and n.endswith('-sim')])==40 and len(r['model_phases'])==12
    for n,js in job_specs.items():
        cap=700 if n.startswith('ga01-') and n.endswith('-sim') else 1800 if n.startswith('ga01-') else 23400 if n=='grasp01-coordinator' else 300 if n in ('grasp01-preflight','grasp01-preprocess') else 900
        assert js['timeout_seconds']==cap
    assert all(sum(x['phase']==phase['phase'] for x in r['model_calls'])<=90 for phase in r['model_phases'])
    created={n:x['created_at'] for n,x in job_specs.items()}
    post_jobs=[n for n in jobnames if n.startswith('grasp01-post-e')]
    if post_jobs:assert datetime.fromisoformat(read(base/'secondary-analysis-freeze.json')['recorded_at_utc'])<min(datetime.fromisoformat(created[n]) for n in post_jobs)
    load_audit=read(base/'source-load-cpu-audit.json');assert not load_audit['cuda_initialized'] and load_audit['new_inference_calls']==0 and len(load_audit['controls'])==4
    assert max(datetime.fromisoformat(jobs[f'grasp01-prepare-e{o}']['finished_at']) for o in ORIGINS)<min(datetime.fromisoformat(created[n]) for n in jobnames if n.startswith('ga01-') and n.endswith('-sim'))
    provenance={}
    for n in sorted(jobnames):
        if n=='grasp01-coordinator':continue
        path=art/n/'provenance.json' if n.startswith('ga01-') else base/n.removeprefix('grasp01-')/'provenance.json';pp=read(path);assert pp['source_commit']==spec['source_commit']
        if pp['gpu_before']:
            uuid,used,util=[x.strip() for x in pp['gpu_before'].split(',')];assert int(used)<=512 and int(util)==0 and uuid not in read(root/'configs/dgx-exclusions.json')['excluded_gpu_uuids']
        provenance[n]={'source_commit':pp['source_commit'],'gpu_before':pp['gpu_before'],'sha256':sha(path),'sif_sha256':pp.get('sif_sha256',pp.get('sif',{}).get('sif_sha256'))}
    stages=[base/f'{s}-e{o}' for s in ('prepare','post') for o in ORIGINS];generations=len(calls)+sum(len(list(x.glob('request*.json'))) for x in stages);assert generations<=1276
    model_jobs={x['job'] for x in r['model_phases']}|{n for n in jobs if n.startswith(('grasp01-prepare-e','grasp01-post-e'))}
    seconds=sum(jobs[n]['elapsed_seconds'] for n in model_jobs);assert seconds<=28800
    size=sum(f.stat().st_size for folder in stages for f in folder.rglob('*') if f.is_file());assert size<=1073741824
    gpus=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True)
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True);selected=[x for x in gpus.splitlines() if int(x.split(',')[0]) in (1,2)]
    idle=all(int(x.split(',')[2])<=512 and int(x.split(',')[3])==0 and x.split(',')[1].strip() not in apps for x in selected)
    return {'audited':True,'source_commit':spec['source_commit'],'new_and_control_source_commands_checked':checked,'cached_baseline_commands_rechecked':cached_checked,'unique_prefix_commands_checked':prefix_checked,
        'recomputed_admissions':admissions,'endpoint_repeats':repeats,'interventions':interventions,'physical_diagnostics_not_utility':qualities,'reference_storage_bytes':reference_bytes,
        'collection_calls':len(calls),'all_generation_calls':generations,'model_gpu_job_seconds':seconds,'prepared_evidence_bytes':size,'all_jobs_terminal':True,'jobs':jobs,'worker_provenance':provenance,
        'job_created_at':created,'job_spec_sha256':{n:sha(root/'outputs/jobs'/n/'job.json') for n in jobnames},
        'all_predictions_sealed_before_new_execution':True,'selected_gpus_idle':idle,'selected_gpus':selected,'prior_results_sha256_unchanged':allocation['prior_results_sha256']}
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('/raid/users_data/nsassy/World-Model-Decisions'));p.add_argument('--export',action='store_true');a=p.parse_args()
    audit=verify(a.root);base=a.root/'outputs/grasp_approaches_2026-11-12';dest=base/'export-01';dest.mkdir();(dest/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    if not a.export:print(json.dumps(audit));return
    files=[]
    for name in ['source-input','grasp-01','preflight','preprocess']+[f'{s}-e{o}' for s in ('prepare','post') for o in (218,219,220,221)]:
        for f in (base/name).rglob('*'):
            if f.is_file() and f.suffix!='.log':files.append((f,name+'/'+str(f.relative_to(base/name))))
    for name in ('allocation.json','coordinator-result.json','source-load-cpu-audit.json','secondary-analysis-freeze.json','checkpoint-metadata-audit.json'):files.append((base/name,name))
    r=read(base/'grasp-01/result.json');simjobs={x['sim_job'] for x in r['new_branches']+r['controls']};modeljobs={x['job'] for x in r['model_phases']}
    for job in simjobs:
        path=a.root/'outputs/dgx_limits_2026-11-04'/job
        for f in path.rglob('*'):
            if f.is_file():files.append((f,'artifacts/'+job+'/'+str(f.relative_to(path))))
    for job in modeljobs:
        f=a.root/'outputs/dgx_limits_2026-11-04'/job/'provenance.json';files.append((f,'artifacts/'+job+'/provenance.json'))
    for job in audit['jobs']:
        for name in ('job.json','result.json'):files.append((a.root/'outputs/jobs'/job/name,'jobs/'+job+'/'+name))
    files.append((dest/'audit.json','audit.json'));archive=dest/'evidence.tar.gz'
    with archive.open('xb') as out,tarfile.open(fileobj=out,mode='w:gz') as tar:
        for f,name in files:assert not f.is_symlink() and f.resolve().is_relative_to(a.root.resolve());tar.add(f,arcname=name,recursive=False)
    assert archive.stat().st_size<2147483648
    m={'bytes':archive.stat().st_size,'sha256':sha(archive),'archive':str(archive),'audited':True};(dest/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m))
if __name__=='__main__':main()
