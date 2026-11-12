"""Post-run independent recheck and private export; no new simulator calls."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions');BASE=ROOT/'outputs/recovery_calibration_2026-11-12'
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.recovery_calibration import ORIGINS,PLANS,read_commands
def read(p):return json.loads(Path(p).read_text())


def main():
    r=read(BASE/'result02.json');a=read(BASE/'allocation02.json');assert r['status']=='completed' and len(r['episodes'])==23
    assert not r.get('cleanup_error') and r['model_calls']==r['full_task_trials']==0
    assert all(sha256_file(ROOT/n)==h for n,h in a['source_sha256'].items())
    assert all(sha256_file(BASE/'input02'/n)==h for n,h in a['input_sha256'].items())
    assert all(sha256_file(ROOT/n)==h for n,h in a['prior_results_sha256'].items())
    assert all(sha256_file(ROOT/n)==h for n,h in a['preserved_failure_sha256'].items())
    old=read(BASE/'allocation.json')
    assert all(hashlib.sha256(subprocess.check_output(['git','show',old['source_commit']+':'+n],cwd=ROOT)).hexdigest()==h for n,h in old['source_sha256'].items())
    assert all(sha256_file(BASE/'input'/n)==h for n,h in old['input_sha256'].items())
    spec=importlib.util.spec_from_file_location('independent_recovery_audit',ROOT/'diagnostics/recovery_calibration_2026-11-12/audit.py')
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    expected={(o,p,k) for o in ORIGINS for p in PLANS for k in (0,1)}-{(218,'base_hold',0)}
    assert {(x['origin'],x['plan'],x['repeat']) for x in r['episodes']}==expected
    for row in r['episodes']:assert audit.audit_episode(ROOT,BASE,row['job'],row['origin'],row['plan'],row['repeat'])==row
    invalid=a['preserved_invalid_slot'];bad=ROOT/'outputs/dgx_limits_2026-11-04'/invalid['job'];ep=read(bad/'episode.json')
    ss=audit.lines(bad/'steps.jsonl');tt=audit.lines(bad/'task-trace.jsonl');prefix=read(BASE/'input/prefixes/origin218.json')
    assert len(ss)==97 and len(tt)==98 and [x['actual_action'][:7] for x in ss[:96]]==prefix['actions']
    pack=read(BASE/'input/pack.json');case=next(x for x in pack['cases'] if x['origin']==218)
    original=read_commands(BASE/'input/candidates'/case['candidate']/'candidate.npz',32)
    assert ss[-1]['actual_action'][:7]==original[0] and read_commands(bad/'commands.npz',1)==[original[0]]
    assert not any(x['native_success'] for x in tt) and ep['full_task_outcome'] is None and ep['status']=='incomplete'
    from wmd.comparison import admit_start
    from wmd.coffee_sampling import legal_delta
    invalid_admissions={}
    for name,obs,count in [('initial',prefix['initial_observation'],0),('decision',prefix['decision_observation'],96)]:
        delta=legal_delta(BASE/'input/observations'/obs/'observation.npz',bad/ep['observations'][str(count)]['folder']/'observation.npz')
        check=admit_start(*audit.state(BASE/'input/references/origin218'/name),*audit.state(bad/name),delta,read(BASE/'input/protocol.json'))
        assert check==ep['admissions'][name] and check['development_admitted'];invalid_admissions[name]=check
    jobs={x['job'] for x in r['episodes']}|{invalid['job'],'recovery01-coordinator','recovery02-coordinator'}
    results={j:read(ROOT/'outputs/jobs'/j/'result.json') for j in sorted(jobs)};assert len(jobs)==26
    assert {j for j,x in results.items() if x['state']!='succeeded'}=={invalid['job'],'recovery01-coordinator'}
    assert all(results[j]['state']=='failed' for j in (invalid['job'],'recovery01-coordinator'))
    sim_seconds=sum(x['elapsed_seconds'] for j,x in results.items() if j.startswith('rc01-'));assert sim_seconds<=4320
    coor_seconds=sum(results[j]['elapsed_seconds'] for j in ('recovery01-coordinator','recovery02-coordinator'));assert coor_seconds<=4500
    references=sum(x['reference_storage_bytes'] for x in r['episodes'])+ep['reference_storage_bytes'];assert references<=1073741824
    first={}
    for o in ORIGINS:
        for p in PLANS:
            options=[x for x in r['episodes'] if x['origin']==o and x['plan']==p]
            first[o,p]=min(options,key=lambda x:x['repeat'])
    baseline_positive=first[219,'base_hold']['grasp_diagnostic']['held_lift_proxy']
    routes={}
    for p in PLANS[1:]:
        motion=all(first[o,p]['motion'] and first[o,p]['motion']['passed'] for o in ORIGINS)
        rescues=[o for o in ORIGINS if first[o,p]['grasp_diagnostic'] and first[o,'base_hold']['grasp_diagnostic'] and
                 first[o,p]['grasp_diagnostic']['held_lift_proxy'] and not first[o,'base_hold']['grasp_diagnostic']['held_lift_proxy']]
        routes[p]={'motion_pass_all_four_origins':motion,'held_lift_rescues':rescues,
                   'recommend_separately_frozen_full_task_comparison':bool(motion and rescues and baseline_positive)}
    selected=subprocess.check_output(['nvidia-smi','-i','1','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    fields=[x.strip() for x in selected.split(',')];idle=int(fields[2])<=512 and int(fields[3])==0 and fields[1] not in apps
    summary={'status':'completed','valid_completed_slots':23,'invalid_preserved_slots':[invalid],'simulator_attempts':24,'source_commit':a['source_commit'],
        'source01_commit':old['source_commit'],'source01_git_objects_verified':True,'commands_checked':sum(x['commands_checked'] for x in r['episodes'])+97,
        'admissions_recomputed':sum(len(x['admissions']) for x in r['episodes'])+len(invalid_admissions),'invalid_attempt_admissions':invalid_admissions,
        'endpoint_replay_pairs':sum(x['exact_command_replay'] for x in r['episodes']),
        'all_owned_jobs_terminal':True,'jobs':results,'simulator_gpu_job_seconds':sim_seconds,'coordinator_job_seconds_combined':coor_seconds,
        'reference_storage_bytes':references,'selected_gpu':selected,'selected_gpu_idle':idle,
        'positive219_baseline_held_lift':baseline_positive,'routes':routes,'prior_results_sha256_unchanged':a['prior_results_sha256'],
        'preserved_setup_failure_hashes_verified':len(a['preserved_failure_sha256']),'source_hashes_verified':len(a['source_sha256']),
        'model_calls':0,'full_task_trials':0,'episodes':r['episodes'],
        'scope':'Development motion/grasp feasibility only; native task utility and prediction benefit unmeasured.'}
    dest=BASE/'export-01';dest.mkdir();(dest/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    files=[]
    for folder in ('input','input02','recorded'):
        files += [(p,folder+'/'+str(p.relative_to(BASE/folder))) for p in sorted((BASE/folder).rglob('*')) if p.is_file()]
    for name in ('allocation.json','allocation02.json','result.json','result02.json'):files.append((BASE/name,name))
    simjobs={j for j in jobs if j.startswith('rc01-')}
    for job in simjobs:
        folder=ROOT/'outputs/dgx_limits_2026-11-04'/job
        files += [(p,'artifacts/'+job+'/'+str(p.relative_to(folder))) for p in sorted(folder.rglob('*')) if p.is_file()]
    for job in jobs:
        folder=ROOT/'outputs/jobs'/job
        files += [(p,'jobs/'+job+'/'+str(p.relative_to(folder))) for p in sorted(folder.iterdir()) if p.is_file()]
    files.append((dest/'audit.json','audit.json'));archive=dest/'evidence.tar.gz'
    with archive.open('xb') as raw,tarfile.open(fileobj=raw,mode='w:gz') as t:
        for p,name in files:assert not p.is_symlink() and p.resolve().is_relative_to(ROOT);t.add(p,arcname=name,recursive=False)
    assert archive.stat().st_size<=1073741824
    manifest={'bytes':archive.stat().st_size,'sha256':sha256_file(archive),'files':len(files),'audited':True}
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({'summary':{k:v for k,v in summary.items() if k not in ('episodes','jobs','prior_results_sha256_unchanged')},'manifest':manifest}))


if __name__=='__main__':main()
