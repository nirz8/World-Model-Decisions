"""Terminal source/native-outcome audit and private export; no new model/sim calls."""
import importlib.util,json,subprocess,sys,tarfile
from pathlib import Path
ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions');BASE=ROOT/'outputs/grasp_completion_2026-11-12';RUN=BASE/'full-01';ART=ROOT/'outputs/dgx_limits_2026-11-04'
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.grasp_completion import slots,summarize
from wmd.coffee_qualification import validate_trace,require_observation
from wmd.recovery_calibration import read_commands
from wmd.core import digest

def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]

def cached_audit(row,source,run):
    out=ART/row['sim_job'];ep=read(out/'episode.json');ss=lines(out/'steps.jsonl');tt=lines(out/'task-trace.jsonl')
    c=validate_trace(ss,tt,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step'])
    assert ep['success']==row['success'] and ep['completed']==row['completed'] and c['commands_checked']==row['actions']
    prefix=read(run/'input/prefixes'/f'origin{row["origin"]}.json');assert [x['actual_action'][:7] for x in ss[:96]]==prefix['actions']
    previous=ep['decision'];offset=96;files=[]
    for chunk in ep['chunks']:
        name=chunk['candidate'];folder=source/'candidates'/name;m=read(folder/'manifest.json');f=folder/'candidate.npz'
        assert sha256_file(f)==m['sha256'] and digest({k:v for k,v in m.items() if k!='digest'})==m['digest']
        obs=source/'observations'/previous['observation'];om=read(obs/'manifest.json');require_observation(om,row['origin'],1,1,offset)
        assert om==previous['observation_manifest'] and m['input_digest']==om['digest'] and sha256_file(obs/'observation.npz')==om['sha256']
        assert m['seed']==(195 if offset==96 else row['continuation_seed'])
        requested=32 if offset==96 else min(16,600-offset);n=min(requested,len(ss)-offset)
        assert chunk['requested_steps']==requested and chunk['steps_executed']==n and chunk['steps']==ss[offset:offset+n]
        assert read_commands(f,32)[:n]==[x['actual_action'][:7] for x in ss[offset:offset+n]]
        offset+=n;assert offset==chunk['total_actions'];previous=chunk
        files += [(p,'cached-source/candidates/'+name+'/'+p.name) for p in folder.iterdir() if p.is_file()]
        files += [(p,'cached-source/observations/'+obs.name+'/'+p.name) for p in obs.iterdir() if p.is_file()]
    assert offset==len(ss)
    final=source/'observations'/previous['observation'];files += [(p,'cached-source/observations/'+final.name+'/'+p.name) for p in final.iterdir() if p.is_file()]
    files += [(p,'cached-artifacts/'+row['sim_job']+'/'+p.name) for p in out.iterdir() if p.is_file()]
    return {**c,'origin':row['origin'],'continuation_seed':row['continuation_seed'],'success':row['success'],
            'source_job':row['sim_job'],'final_task_facts':tt[-1]},files

def main():
    r=read(RUN/'result.json');a=read(BASE/'allocation.json');p=read(RUN/'input/protocol.json')
    assert r['status']=='completed' and len(r['branches'])==36 and not r.get('cleanup_errors')
    assert all(sha256_file(ROOT/n)==h for n,h in a['source_sha256'].items())
    assert all(sha256_file(RUN/'input'/n)==h for n,h in a['input_sha256'].items())
    assert all(sha256_file(ROOT/n)==h for n,h in a['prior_results_sha256'].items())
    assert all(sha256_file(ROOT/n)==h for n,h in a['preserved_failure_sha256'].items())
    assert sha256_file(RUN/'cached-original.json')==a['cached_original_sha256']
    expected={(x['origin'],x['plan'],x['continuation_seed']) for x in slots()}
    assert {(x['origin'],x['plan'],x['continuation_seed']) for x in r['branches']}==expected
    spec=importlib.util.spec_from_file_location('frozen_completion_audit',ROOT/'diagnostics/grasp_completion_2026-11-12/audit.py')
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    for row in r['branches']:
        assert row['status']=='finished' and row['completed'] and row['valid_start']
        assert audit.audit_episode(ROOT,RUN,row['sim_job'],row['origin'],row['plan'],row['continuation_seed'],r['model_calls'])==row['audit']
        assert read(RUN/(row['sim_job']+'-finished.json'))==row
    assert r['summary']==summarize(r['branches'],r['baseline'])
    queries=len(r['model_calls']);assert queries==sum(x['audit']['model_queries'] for x in r['branches'])<=936
    assert len({x['candidate'] for x in r['model_calls']})==queries
    phases=r['model_phases'];assert len(phases)==12
    simjobs={x['sim_job'] for x in r['branches']};modeljobs={x['job'] for x in phases};jobs=simjobs|modeljobs|{'grasp-completion01-coordinator'}
    results={j:read(ROOT/'outputs/jobs'/j/'result.json') for j in sorted(jobs)};assert len(jobs)==49 and all(x['state']=='succeeded' for x in results.values())
    exclusions=read(ROOT/'configs/dgx-exclusions.json')['excluded_gpu_uuids']
    for phase in phases:
        job=phase['job'];js=read(ROOT/'outputs/jobs'/job/'job.json');prov=read(ART/job/'provenance.json')
        assert js['git_status']=='' and js['git_commit']==prov['source_commit']==a['source_commit'] and js['timeout_seconds']==1800
        assert not any('/calibration' in x for x in js['argv'])
        uuid,used,util=[x.strip() for x in prov['gpu_before'].split(',')];assert int(used)<=512 and int(util)==0 and uuid not in exclusions
        assert sum(x['phase']==phase['phase'] for x in r['model_calls'])<=78
    model_seconds=sum(results[j]['elapsed_seconds'] for j in modeljobs);sim_seconds=sum(results[j]['elapsed_seconds'] for j in simjobs)
    assert model_seconds<=21600 and sim_seconds<=25200 and results['grasp-completion01-coordinator']['elapsed_seconds']<=18000
    references=sum(x['audit']['reference_storage_bytes'] for x in r['branches']);assert references==r['reference_storage_bytes']<=1073741824
    cached=[];extra=[];source=ROOT/p['source_original_run']
    assert sha256_file(source/'result.json')==read(RUN/'cached-original.json')['result_sha256']
    for row in r['baseline']:
        checked,files=cached_audit(row,source,RUN);cached.append(checked);extra+=files
    selected=subprocess.check_output(['nvidia-smi','-i','1,2','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).splitlines()
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    idle=True
    for line in selected:
        fields=[x.strip() for x in line.split(',')];idle &= int(fields[2])<=512 and int(fields[3])==0 and fields[1] not in apps
    summary={'status':'completed','source_commit':a['source_commit'],'new_trials':36,'cached_original_trials':12,'unknown_invalid':0,
        'new_commands_checked':sum(x['audit']['commands_checked'] for x in r['branches']),
        'cached_commands_checked':sum(x['commands_checked'] for x in cached),
        'admissions_recomputed':sum(len(x['audit']['admissions']) for x in r['branches']),
        'continuation_queries':queries,'all_jobs_terminal':True,'jobs':results,
        'model_gpu_job_seconds':model_seconds,'simulator_gpu_job_seconds':sim_seconds,
        'coordinator_seconds':results['grasp-completion01-coordinator']['elapsed_seconds'],'reference_storage_bytes':references,
        'selected_gpus':selected,'selected_gpus_idle':bool(idle),'summary':r['summary'],'cached_audits':cached,
        'source_hashes_verified':len(a['source_sha256']),'input_hashes_verified':len(a['input_sha256']),
        'prior_results_sha256_unchanged':a['prior_results_sha256'],'preserved_failure_hashes_verified':len(a['preserved_failure_sha256']),
        'new_weights':0,'training':False,'visual_judge_calls':0,'forecast_quality_comparison':False,
        'scope':'Four development starts; outcome effect of privileged supplied grasp sequences under unchanged legal-input policy continuation.'}
    dest=BASE/'export-01';dest.mkdir();(dest/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    files=[(BASE/'allocation.json','allocation.json'),(dest/'audit.json','audit.json')]
    files += [(f,'full-01/'+str(f.relative_to(RUN))) for f in sorted(RUN.rglob('*')) if f.is_file()]
    for j in sorted(jobs):
        folder=ROOT/'outputs/jobs'/j;files += [(f,'jobs/'+j+'/'+f.name) for f in folder.iterdir() if f.is_file()]
        folder=ART/j
        if folder.exists():files += [(f,'artifacts/'+j+'/'+str(f.relative_to(folder))) for f in sorted(folder.rglob('*')) if f.is_file()]
    files+=extra;unique={}
    for f,name in files:
        assert not f.is_symlink() and f.resolve().is_relative_to(ROOT)
        if name in unique:assert unique[name]==f
        unique[name]=f
    archive=dest/'evidence.tar.gz'
    with archive.open('xb') as raw,tarfile.open(fileobj=raw,mode='w:gz') as t:
        for name,f in sorted(unique.items()):t.add(f,arcname=name,recursive=False)
    assert archive.stat().st_size<=2147483648
    manifest={'bytes':archive.stat().st_size,'sha256':sha256_file(archive),'files':len(unique),'audited':True}
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'summary':{k:v for k,v in summary.items() if k not in ('jobs','cached_audits','prior_results_sha256_unchanged','summary')},'outcomes':r['summary'],'manifest':manifest}))
if __name__=='__main__':main()
