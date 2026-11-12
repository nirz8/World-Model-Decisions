"""Recompute frozen audits and export private evidence; never execute simulation."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions')
BASE=ROOT/'outputs/targeted_grasp_2026-11-12'
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.targeted_grasp import ORIGINS,PLANS

def read(p):return json.loads(Path(p).read_text())

def main():
    r=read(BASE/'result.json');a=read(BASE/'allocation.json')
    assert r['status']=='completed' and len(r['episodes'])==24 and not r.get('cleanup_error')
    assert r['model_calls']==r['full_task_trials']==0 and r['privileged_geometry_proposer']
    assert all(sha256_file(ROOT/n)==h for n,h in a['source_sha256'].items())
    assert all(sha256_file(BASE/'input'/n)==h for n,h in a['input_sha256'].items())
    assert all(sha256_file(ROOT/n)==h for n,h in a['prior_results_sha256'].items())
    assert all(sha256_file(ROOT/n)==h for n,h in a['preserved_failure_sha256'].items())
    controls={}
    for job,checks in a['cpu_geometry_controls'].items():
        folder=ROOT/'outputs/dgx_limits_2026-11-04'/job
        assert sha256_file(folder/'report.json')==checks['report_sha256']
        assert sha256_file(folder/'provenance.json')==checks['provenance_sha256']
        assert sha256_file(ROOT/'outputs/jobs'/job/'result.json')==checks['result_sha256']
        report=read(folder/'report.json');controls[job]=report
        assert report['cpu_only'] and report['environment_resets']==report['physics_steps']==report['model_calls']==0
    assert controls['tg02-geometry']['all_resolved']
    assert controls['tg02-geometry']['target_module_sha256']==sha256_file(ROOT/'src/wmd/targeted_grasp.py')
    spec=importlib.util.spec_from_file_location('frozen_targeted_audit',ROOT/'diagnostics/targeted_grasp_2026-11-12/audit.py')
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    expected={(o,p,k) for o in ORIGINS for p in PLANS for k in (0,1)}
    assert {(x['origin'],x['plan'],x['repeat']) for x in r['episodes']}==expected
    for row in r['episodes']:
        assert audit.audit_episode(ROOT,BASE,row['job'],row['origin'],row['plan'],row['repeat'])==row
        assert read(BASE/(row['job']+'-audited.json'))==row
    jobs={x['job'] for x in r['episodes']}|set(controls)|{'targeted01-coordinator'}
    results={j:read(ROOT/'outputs/jobs'/j/'result.json') for j in sorted(jobs)}
    assert len(jobs)==27 and all(x['state']=='succeeded' for x in results.values())
    seconds=sum(results[x['job']]['elapsed_seconds'] for x in r['episodes']);assert seconds<=4320
    cpu_seconds=sum(results[j]['elapsed_seconds'] for j in controls);assert cpu_seconds<=600
    coordinator_seconds=results['targeted01-coordinator']['elapsed_seconds'];assert coordinator_seconds<=4800
    references=sum(x['reference_storage_bytes'] for x in r['episodes']);assert references<=1073741824
    cells={(o,p):[x for x in r['episodes'] if (x['origin'],x['plan'])==(o,p)] for o in ORIGINS for p in PLANS}
    def passes(o,p):
        rows=cells[o,p]
        return len(rows)==2 and all(x['calibration_complete'] and x['grasp_diagnostic'] and x['grasp_diagnostic']['held_lift_proxy'] for x in rows)
    routes={p:{'rescued_missed_baseline_origins':[o for o in ORIGINS if passes(o,p) and not passes(o,'base_hold')],
               'passed_both_replays_origins':[o for o in ORIGINS if passes(o,p)],
               'preclose_pass_both_replays_origins':[o for o in ORIGINS if all(x['pose_diagnostics'].get('preclose_screen',False) for x in cells[o,p])]}
            for p in PLANS[1:]}
    selected=subprocess.check_output(['nvidia-smi','-i','1','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    fields=[x.strip() for x in selected.split(',')];idle=int(fields[2])<=512 and int(fields[3])==0 and fields[1] not in apps
    summary={'status':'completed','valid_completed_slots':24,'unknown_invalid_slots':0,'simulator_attempts':24,'source_commit':a['source_commit'],
        'commands_checked':sum(x['commands_checked'] for x in r['episodes']),
        'admissions_recomputed':sum(len(x['admissions']) for x in r['episodes'])+sum(x['exact_command_replay'] for x in r['episodes']),
        'feedback_commands_recomputed':sum(x['feedback_commands_recomputed'] for x in r['episodes']),
        'maximum_feedback_recompute_error':max(x['maximum_feedback_recompute_error'] for x in r['episodes']),
        'endpoint_replay_pairs':sum(x['exact_command_replay'] for x in r['episodes']),
        'all_owned_jobs_terminal':True,'jobs':results,'simulator_gpu_job_seconds':seconds,'cpu_job_seconds':cpu_seconds,
        'coordinator_job_seconds':coordinator_seconds,'reference_storage_bytes':references,'selected_gpu':selected,'selected_gpu_idle':idle,
        'positive219_baseline_held_lift':passes(219,'base_hold'),'routes':routes,
        'prior_results_sha256_unchanged':a['prior_results_sha256'],
        'preserved_setup_failure_hashes_verified':len(a['preserved_failure_sha256']),'source_hashes_verified':len(a['source_sha256']),
        'input_hashes_verified':len(a['input_sha256']),'cpu_geometry_controls_sha256':a['cpu_geometry_controls'],
        'model_calls':0,'full_task_trials':0,'privileged_geometry_proposer':True,'episodes':r['episodes'],
        'scope':'Four development starts; short privileged geometry grasp diagnostic. Native full-task utility and prediction benefit unmeasured.'}
    dest=BASE/'export-01';dest.mkdir();(dest/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    files=[]
    for name in ('input','recorded'):
        folder=BASE/name
        files += [(p,name+'/'+str(p.relative_to(folder))) for p in sorted(folder.rglob('*')) if p.is_file()]
    for name in ('allocation.json','result.json'):files.append((BASE/name,name))
    for job in {x['job'] for x in r['episodes']}|set(controls):
        folder=ROOT/'outputs/dgx_limits_2026-11-04'/job
        files += [(p,'artifacts/'+job+'/'+str(p.relative_to(folder))) for p in sorted(folder.rglob('*')) if p.is_file()]
    for job in sorted(jobs):
        folder=ROOT/'outputs/jobs'/job
        files += [(p,'jobs/'+job+'/'+str(p.relative_to(folder))) for p in sorted(folder.iterdir()) if p.is_file()]
    files.append((dest/'audit.json','audit.json'));archive=dest/'evidence.tar.gz'
    assert len({n for _,n in files})==len(files)
    with archive.open('xb') as raw,tarfile.open(fileobj=raw,mode='w:gz') as tar:
        for p,name in files:
            assert not p.is_symlink() and p.resolve().is_relative_to(ROOT)
            tar.add(p,arcname=name,recursive=False)
    assert archive.stat().st_size<=1073741824
    manifest={'bytes':archive.stat().st_size,'sha256':sha256_file(archive),'files':len(files),'audited':True}
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'summary':{k:v for k,v in summary.items() if k not in ('episodes','jobs','prior_results_sha256_unchanged')},'manifest':manifest}))

if __name__=='__main__':main()
