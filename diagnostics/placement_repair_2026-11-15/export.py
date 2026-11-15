"""Independent terminal audit and private export for either finite placement stage."""
import argparse,hashlib,importlib.util,json,math,subprocess,sys,tarfile
from pathlib import Path
ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions');sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.core import digest

def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def main():
    q=argparse.ArgumentParser();q.add_argument('--stage',choices=['repair','release'],required=True);args=q.parse_args()
    kind='placement_'+args.stage;name=kind+'_2026-11-15';base=ROOT/'outputs'/name;a=read(base/'allocation.json');r=read(base/'result.json')
    release=args.stage=='release';count=9 if release else 16;coordinator=f'placement-{args.stage}-20261115-01'
    assert r['status']=='completed' and len(r['episodes'])==count and not r.get('cleanup_error')
    historical=0
    for n,h in a['source_sha256'].items():
        raw=subprocess.check_output(['git','show',f'{a["source_commit"]}:{n}'],cwd=ROOT)
        assert hashlib.sha256(raw).hexdigest()==h
        if sha256_file(ROOT/n)!=h:historical+=1
    for key in ('prior_results_sha256','preserved_failure_sha256'):
        assert all(sha256_file(ROOT/n)==h for n,h in a[key].items())
    assert all(sha256_file(base/'input'/n)==h for n,h in a['input_sha256'].items())
    spec=importlib.util.spec_from_file_location('placement_final_audit',ROOT/'diagnostics'/name/'audit.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    jobs={coordinator};frames=commands=feedback=0;maximum_geometry_error=0.;storage=0;admissions=0;replays=[]
    expected={(o,p,rep) for o in (218,219,220,221) for p in ('body_target','handle_target') for rep in ((0,1) if not release or (o,p)==(218,'body_target') else (0,))}
    assert {(x['origin'],x['plan'],x['repeat']) for x in r['episodes']}==expected
    for row in r['episodes']:
        job=row['job'];jobs.add(job);out=ROOT/'outputs/dgx_limits_2026-11-04'/job
        checked=audit.audit_episode(ROOT,base,job,row['origin'],row['plan'],row['repeat']);assert checked==row
        ep=read(out/'episode.json');tt=lines(out/'task-trace.jsonl');ss=lines(out/'steps.jsonl')
        for t in tt:
            obj=t['object_position'];target=t['target_site_position'];hand=t['gripper_site_position']
            true=(math.dist(obj[:2],target[:2]),abs(obj[2]-target[2]),math.dist(obj,hand))
            reported=[t[k] for k in ('target_xy_distance','target_abs_z_distance','gripper_object_distance')]
            error=max(abs(x-y) for x,y in zip(true,reported));maximum_geometry_error=max(maximum_geometry_error,error);assert error<=1e-12
            assert (true[0]<.04 and true[1]<.10 and true[2]>.25)==t['native_success']
            frames+=1
        for key,ob in ep['observations'].items():
            folder=out/ob['folder'];m=read(folder/'manifest.json')
            assert m==ob['manifest'] and m['instruction']=='pick the mug from the counter and place it under the coffee machine dispenser'
            assert sha256_file(folder/'observation.npz')==m['sha256'] and digest({k:v for k,v in m.items() if k!='digest'})==m['digest']
        if row['repeat']:
            first=ROOT/'outputs/dgx_limits_2026-11-04'/job.replace('-r1','-r0')
            same=tt==lines(first/'task-trace.jsonl');assert same
            replays.append({'job':job,'entire_task_path_exact':same})
        commands+=checked['commands_checked'];feedback+=checked['feedback_commands_recomputed'];storage+=checked['reference_storage_bytes'];admissions+=len(checked['admissions'])
    results={j:read(ROOT/'outputs/jobs'/j/'result.json') for j in sorted(jobs)}
    assert len(jobs)==count+1 and all(x['state']=='succeeded' for x in results.values())
    assert storage<=1073741824 and r['seconds']<=(2500 if release else 4500)
    gpu=subprocess.check_output(['nvidia-smi','-i','1,2','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).splitlines()
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    idle=all(int(f[2])<=512 and int(f[3])==0 and f[1] not in apps for line in gpu for f in [[v.strip() for v in line.split(',')]])
    summary={'status':'completed','stage':args.stage,'source_commit':a['source_commit'],'trials':count,'independent_origins':4,
        'unique_origin_grasp_cells':8,'successes':sum(x['success'] for x in r['episodes']),
        'first_execution_successes':sum(x['success'] for x in r['episodes'] if not x['repeat']),
        'unknown_invalid':0,'commands_checked':commands,'native_geometry_frames_checked':frames,'maximum_geometry_metric_error':maximum_geometry_error,
        'feedback_commands_recomputed':feedback,'admissions_recomputed':admissions,'reference_storage_bytes':storage,'exact_replays':replays,
        'model_calls':0,'all_jobs_terminal':True,'jobs':results,'coordinator_seconds':r['seconds'],
        'simulator_gpu_job_seconds':sum(v['elapsed_seconds'] for k,v in results.items() if k!=coordinator),
        'source_hashes_checked':len(a['source_sha256']),'source_files_verified_via_historical_git_object':historical,
        'input_hashes_checked':len(a['input_sha256']),'prior_results_sha256_unchanged':a['prior_results_sha256'],
        'preserved_failure_hashes_checked':len(a['preserved_failure_sha256']),'selected_gpu_states':gpu,'selected_gpus_idle':idle,
        'episodes':r['episodes'],'posthoc_export_helper_sha256':sha256_file(Path(__file__))}
    dest=base/'export-01';dest.mkdir();(dest/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    files={}
    for f in sorted(base.rglob('*')):
        if f.is_file() and not f.is_relative_to(dest):files['run/'+str(f.relative_to(base))]=f
    files['audit.json']=dest/'audit.json'
    for j in sorted(jobs):
        for prefix,folder in [('jobs',ROOT/'outputs/jobs'/j),('artifacts',ROOT/'outputs/dgx_limits_2026-11-04'/j)]:
            if folder.exists():
                for f in sorted(folder.rglob('*')):
                    if f.is_file():files[prefix+'/'+j+'/'+str(f.relative_to(folder))]=f
    archive=dest/'evidence.tar.gz'
    with archive.open('xb') as raw,tarfile.open(fileobj=raw,mode='w:gz') as tar:
        for name,f in sorted(files.items()):
            assert not f.is_symlink() and f.resolve().is_relative_to(ROOT);tar.add(f,arcname=name,recursive=False)
    assert archive.stat().st_size<=2147483648
    manifest={'bytes':archive.stat().st_size,'sha256':sha256_file(archive),'files':len(files),'audited':True}
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'stage':args.stage,'successes':summary['successes'],'unique_successes':summary['first_execution_successes'],'trials':count,'jobs':len(jobs),'commands':commands,'geometry_frames':frames,'idle':idle,'manifest':manifest}))
if __name__=='__main__':main()
