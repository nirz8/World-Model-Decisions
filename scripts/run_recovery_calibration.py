"""Freeze or execute the finite24-replay robot-only recovery calibration."""
import argparse
import importlib.util
import json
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


def run():
    clean();p=read(BASE/'input/protocol.json');require_protocol(p);a=read(BASE/'allocation.json');assert a['source_commit']==commit()
    (BASE/'recorded').mkdir();out={'status':'running','episodes':[],'model_calls':0,'full_task_trials':0};started=time.monotonic();active=None
    def interrupted(signum,frame):raise KeyboardInterrupt(f'Calibration interrupted by{signum}')
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,interrupted)
    module=importlib.util.spec_from_file_location('recovery_audit',ROOT/'diagnostics/recovery_calibration_2026-11-12/audit.py')
    audit=importlib.util.module_from_spec(module);module.loader.exec_module(audit)
    def check():
        assert time.monotonic()-started<4500
        assert all(sha256_file(ROOT/n)==h for n,h in a['source_sha256'].items())
        assert all(sha256_file(BASE/'input'/n)==h for n,h in a['input_sha256'].items())
        assert all(sha256_file(ROOT/n)==h for n,h in a['prior_results_sha256'].items())
    try:
        for o in ORIGINS:
            for plan in PLANS:
                for repeat in (0,1):
                    check();job=f'rc01-e{o}-{plan}-r{repeat}'
                    cmd=[sys.executable,'-B','scripts/dgx_run.py','--job-id',job,'--image','sim','--gpu','1','--timeout','180',
                         '--kitchen','--readonly-xml','--context-cleanup','--recovery-input',str(BASE/'input')]
                    recorded=BASE/'recorded'/f'e{o}-{plan}'
                    if repeat:cmd+=['--recovery-replay',str(recorded)]
                    cmd+=['diagnostics/recovery_calibration_2026-11-12/worker.py','--origin',str(o),'--plan',plan,'--repeat',str(repeat)]
                    with (BASE/(job+'.stdout.log')).open('x') as stdout,(BASE/(job+'.stderr.log')).open('x') as stderr:
                        active=subprocess.Popen(cmd,cwd=ROOT,stdout=stdout,stderr=stderr)
                        code=active.wait(timeout=min(210,4500-(time.monotonic()-started)))
                    assert code==0,f'Calibration job failed: {job}'
                    active=None
                    row=audit.audit_episode(ROOT,BASE,job,o,plan,repeat);out['episodes'].append(row)
                    assert sum(x['reference_storage_bytes'] for x in out['episodes'])<=p['reference_storage_maximum_bytes']
                    if not repeat:
                        recorded.mkdir();source=ROOT/'outputs/dgx_limits_2026-11-04'/job/'commands.npz';shutil.copyfile(source,recorded/'commands.npz')
                        publish(recorded/'manifest.json',{'origin':o,'plan':plan,'repeat':0,'commands_sha256':sha256_file(source),'command_count':row['commands_checked']-96})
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
        out['seconds']=time.monotonic()-started;publish(BASE/'result.json',out)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--freeze',action='store_true');p.add_argument('--run',action='store_true');args=p.parse_args()
    assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005 and args.freeze!=args.run
    freeze() if args.freeze else run()
