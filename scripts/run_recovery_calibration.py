"""Freeze or execute the finite24-replay robot-only recovery calibration."""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import publish
from wmd.grasp_approaches import validate_prefix
from wmd.recovery_calibration import ORIGINS,PLANS,read_commands,require_protocol
BASE=ROOT/'outputs/recovery_calibration_2026-11-12'
def read(p):return json.loads(Path(p).read_text())
def commit():return subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
def clean():assert subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True)==''


def freeze():
    clean();p=read(ROOT/'configs/recovery-calibration-2026-11-12.json');require_protocol(p)
    BASE.mkdir();incoming=BASE/'input';incoming.mkdir()
    for n in ('prefixes','observations','references','candidates'):(incoming/n).mkdir()
    publish(incoming/'protocol.json',p);old=ROOT/p['source_run'];r=read(old/'result.json')
    assert r['status']=='completed';cases=[]
    for o in ORIGINS:
        prefix=read(old/'prefixes'/f'origin{o}.json');validate_prefix(prefix,o)
        publish(incoming/'prefixes'/f'origin{o}.json',prefix)
        plan=r['origins'][str(o)]['plans']['5'];baseline=next(x for x in r['branches'] if x['origin']==o and x['plan_steps']==5 and x['repeat']==0)
        obs128=baseline['nominal32_receipt']['observation']
        for obs in (prefix['initial_observation'],prefix['decision_observation'],obs128):
            shutil.copytree(old/'observations'/obs,incoming/'observations'/obs)
        for chunk in set(prefix['source_chunks']+[plan['candidate']]):
            shutil.copytree(old/'candidates'/chunk,incoming/'candidates'/chunk)
        ref=incoming/'references'/f'origin{o}';ref.mkdir()
        for name in ('initial','decision'):shutil.copytree(old/'references'/f'origin{o}'/name,ref/name)
        shutil.copytree(ROOT/'outputs/dgx_limits_2026-11-04'/baseline['sim_job']/'afterfirst',ref/'baseline128')
        cases.append({'origin':o,'candidate':plan['candidate'],'baseline128_observation':obs128})
    publish(incoming/'pack.json',{'schema':'wmd.recovery-input.v1','cases':cases})
    previous=read(ROOT/'outputs/grasp_approaches_2026-11-12/allocation.json')['prior_results_sha256']
    previous={**previous,'outputs/grasp_approaches_2026-11-12/grasp-01/result.json':sha256_file(ROOT/'outputs/grasp_approaches_2026-11-12/grasp-01/result.json')}
    assert len(previous)==12 and all(sha256_file(ROOT/n)==h for n,h in previous.items())
    files=subprocess.check_output(['git','ls-files','src','scripts','configs','diagnostics/recovery_calibration_2026-11-12','docs/RECOVERY_CALIBRATION_2026-11-12.md'],cwd=ROOT,text=True).splitlines()
    publish(BASE/'allocation.json',{'source_commit':commit(),'source_sha256':{n:sha256_file(ROOT/n) for n in files},
            'input_sha256':{str(n.relative_to(incoming)):sha256_file(n) for n in sorted(incoming.rglob('*')) if n.is_file()},'prior_results_sha256':previous})
    print(json.dumps({'frozen':True,'source_files':len(files),'cases':len(cases),'previous_results':len(previous)}))


def amend_frame_setup():
    clean();old=read(BASE/'allocation.json');failed=read(BASE/'result.json')
    job='rc01-e218-base_hold-r0';path=ROOT/'outputs/dgx_limits_2026-11-04'/job;ep=read(path/'episode.json')
    assert failed['status']=='incomplete' and failed['episodes']==[] and ep['actions_executed']==97 and ep['origin']==218 and ep['plan']=='base_hold'
    assert all(sha256_file(BASE/'input'/n)==h for n,h in old['input_sha256'].items())
    assert all(sha256_file(ROOT/n)==h for n,h in old['prior_results_sha256'].items())
    before=read(ROOT/'outputs/jobs/recovery01-coordinator/result.json');assert before['state']=='failed'
    incoming=BASE/'input02';shutil.copytree(BASE/'input',incoming,ignore=shutil.ignore_patterns('protocol.json'))
    p=read(ROOT/'configs/recovery-calibration-2026-11-12.json');require_protocol(p);assert p['frame_setup_amendment']==2
    publish(incoming/'protocol.json',p)
    files=subprocess.check_output(['git','ls-files','src','scripts','configs','diagnostics/recovery_calibration_2026-11-12','docs/RECOVERY_CALIBRATION_2026-11-12.md'],cwd=ROOT,text=True).splitlines()
    preserve=[BASE/'allocation.json',BASE/'result.json',BASE/'input/protocol.json']
    for name in ('recovery01-coordinator',job):preserve+=list((ROOT/'outputs/jobs'/name).glob('*'))
    preserve+=list(path.rglob('*'))
    publish(BASE/'allocation02.json',{'source_commit':commit(),'supersedes_source_only_for_unrun_slots':old['source_commit'],
            'source_sha256':{n:sha256_file(ROOT/n) for n in files},
            'input_sha256':{str(n.relative_to(incoming)):sha256_file(n) for n in sorted(incoming.rglob('*')) if n.is_file()},
            'prior_results_sha256':old['prior_results_sha256'],
            'preserved_failure_sha256':{str(n.relative_to(ROOT)):sha256_file(n) for n in preserve if n.is_file()},
            'preserved_invalid_slot':{'origin':218,'plan':'base_hold','repeat':0,'job':job,'commands_executed':97,'full_task_outcome':None},
            'remaining_simulator_slots':23,'remaining_coordinator_seconds':4500-math.ceil(before['elapsed_seconds'])})
    print(json.dumps({'amended_before_any_recovery_commands':True,'invalid_slot_not_retried':job,'remaining_slots':23}))


def run(resume=False):
    clean();incoming=BASE/('input02' if resume else 'input');p=read(incoming/'protocol.json');require_protocol(p)
    a=read(BASE/('allocation02.json' if resume else 'allocation.json'));assert a['source_commit']==commit()
    if resume:assert (BASE/'recorded').is_dir() and not list((BASE/'recorded').iterdir())
    else:(BASE/'recorded').mkdir()
    limit=a['remaining_coordinator_seconds'] if resume else 4500
    out={'status':'running','episodes':[],'model_calls':0,'full_task_trials':0,
         'preserved_invalid_slot':a.get('preserved_invalid_slot')};started=time.monotonic();active=None
    def interrupted(signum,frame):raise KeyboardInterrupt(f'Calibration interrupted by{signum}')
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,interrupted)
    module=importlib.util.spec_from_file_location('recovery_audit',ROOT/'diagnostics/recovery_calibration_2026-11-12/audit.py')
    audit=importlib.util.module_from_spec(module);module.loader.exec_module(audit)
    def check():
        assert time.monotonic()-started<limit
        assert all(sha256_file(ROOT/n)==h for n,h in a['source_sha256'].items())
        assert all(sha256_file(incoming/n)==h for n,h in a['input_sha256'].items())
        assert all(sha256_file(ROOT/n)==h for n,h in a['prior_results_sha256'].items())
        assert all(sha256_file(ROOT/n)==h for n,h in a.get('preserved_failure_sha256',{}).items())
    try:
        for o in ORIGINS:
            for plan in PLANS:
                for repeat in (0,1):
                    if resume and (o,plan,repeat)==(218,'base_hold',0):continue
                    check();job=f'rc01-e{o}-{plan}-r{repeat}'
                    cmd=[sys.executable,'-B','scripts/dgx_run.py','--job-id',job,'--image','sim','--gpu','1','--timeout','180',
                         '--kitchen','--readonly-xml','--context-cleanup','--recovery-input',str(incoming)]
                    recorded=BASE/'recorded'/f'e{o}-{plan}'
                    record_only=resume and (o,plan,repeat)==(218,'base_hold',1)
                    if repeat and not record_only:cmd+=['--recovery-replay',str(recorded)]
                    cmd+=['diagnostics/recovery_calibration_2026-11-12/worker.py','--origin',str(o),'--plan',plan,'--repeat',str(repeat)]
                    if record_only:cmd+=['--record-only']
                    with (BASE/(job+'.stdout.log')).open('x') as stdout,(BASE/(job+'.stderr.log')).open('x') as stderr:
                        active=subprocess.Popen(cmd,cwd=ROOT,stdout=stdout,stderr=stderr)
                        code=active.wait(timeout=min(210,limit-(time.monotonic()-started)))
                    assert code==0,f'Calibration job failed: {job}'
                    active=None
                    row=audit.audit_episode(ROOT,BASE,job,o,plan,repeat);out['episodes'].append(row)
                    preserved_bytes=read(ROOT/'outputs/dgx_limits_2026-11-04'/a['preserved_invalid_slot']['job']/'episode.json')['reference_storage_bytes'] if resume else 0
                    assert sum(x['reference_storage_bytes'] for x in out['episodes'])+preserved_bytes<=p['reference_storage_maximum_bytes']
                    if not repeat or record_only:
                        recorded.mkdir();source=ROOT/'outputs/dgx_limits_2026-11-04'/job/'commands.npz';shutil.copyfile(source,recorded/'commands.npz')
                        publish(recorded/'manifest.json',{'origin':o,'plan':plan,'repeat':repeat,'commands_sha256':sha256_file(source),'command_count':row['commands_checked']-96})
                    publish(BASE/(job+'-audited.json'),row)
                    print(json.dumps({'job':job,'completed_episodes':len(out['episodes']),'motion':row['motion'],
                                      'grasp_diagnostic':row['grasp_diagnostic'],'seconds':time.monotonic()-started}),flush=True)
        check();out['status']='completed'
    except BaseException as exc:
        out.update(status='incomplete',error=repr(exc));raise
    finally:
        if active is not None and active.poll() is None:
            active.terminate()
            try:active.wait(timeout=30)
            except subprocess.TimeoutExpired:
                out['cleanup_error']='Owned launcher did not finish cleanup within30s'
        out['seconds']=time.monotonic()-started;publish(BASE/('result02.json' if resume else 'result.json'),out)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--freeze',action='store_true');p.add_argument('--run',action='store_true')
    p.add_argument('--amend-frame-setup',action='store_true');p.add_argument('--resume-unrun',action='store_true');args=p.parse_args()
    assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
    assert sum((args.freeze,args.run,args.amend_frame_setup,args.resume_unrun))==1
    if args.freeze:freeze()
    elif args.amend_frame_setup:amend_frame_setup()
    else:run(resume=args.resume_unrun)
