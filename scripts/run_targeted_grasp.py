"""Freeze or execute the finite24-replay geometry-targeted grasp diagnostic."""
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
from wmd.targeted_grasp import ORIGINS,PLANS,require_protocol
BASE=ROOT/'outputs/targeted_grasp_2026-11-12'
def read(p):return json.loads(Path(p).read_text())
def commit():return subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
def clean():assert subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True)==''


def freeze():
    clean();p=read(ROOT/'configs/targeted-grasp-2026-11-12.json');require_protocol(p)
    old=ROOT/'outputs/recovery_calibration_2026-11-12';previous=read(old/'allocation02.json')
    assert read(old/'result02.json')['status']=='completed'
    geometry=ROOT/'outputs/dgx_limits_2026-11-04/tg02-geometry';g=read(geometry/'report.json')
    assert g['cpu_only'] and g['all_resolved'] and g['environment_resets']==g['physics_steps']==g['model_calls']==0
    assert g['target_module_sha256']==sha256_file(ROOT/'src/wmd/targeted_grasp.py')
    assert read(ROOT/'outputs/jobs/tg02-geometry/result.json')['state']=='succeeded'
    BASE.mkdir();incoming=BASE/'input';incoming.mkdir()
    for name in ('prefixes','observations','references','candidates'):
        shutil.copytree(old/'input02'/name,incoming/name)
    publish(incoming/'protocol.json',p);pack=read(old/'input02/pack.json');pack['schema']='wmd.targeted-grasp-input.v1';publish(incoming/'pack.json',pack)
    shutil.copytree(geometry,incoming/'geometry')
    priors={**previous['prior_results_sha256'],'outputs/recovery_calibration_2026-11-12/result02.json':sha256_file(old/'result02.json')}
    assert len(priors)==13 and all(sha256_file(ROOT/n)==h for n,h in priors.items())
    assert all(sha256_file(ROOT/n)==h for n,h in previous['preserved_failure_sha256'].items())
    geometry_controls={}
    for job in ('tg01-geometry','tg02-geometry'):
        folder=ROOT/'outputs/dgx_limits_2026-11-04'/job
        geometry_controls[job]={'report_sha256':sha256_file(folder/'report.json'),'provenance_sha256':sha256_file(folder/'provenance.json'),
                                'result_sha256':sha256_file(ROOT/'outputs/jobs'/job/'result.json')}
    files=subprocess.check_output(['git','ls-files','src','scripts','configs','diagnostics/targeted_grasp_2026-11-12','docs/TARGETED_GRASP_2026-11-12.md'],cwd=ROOT,text=True).splitlines()
    publish(BASE/'allocation.json',{'source_commit':commit(),'source_sha256':{n:sha256_file(ROOT/n) for n in files},
            'input_sha256':{str(n.relative_to(incoming)):sha256_file(n) for n in sorted(incoming.rglob('*')) if n.is_file()},
            'prior_results_sha256':priors,'preserved_failure_sha256':previous['preserved_failure_sha256'],'cpu_geometry_controls':geometry_controls})
    print(json.dumps({'frozen':True,'source_files':len(files),'cases':len(pack['cases']),'previous_results':len(priors),'cpu_geometry_checks':2}))


def run():
    clean();incoming=BASE/'input';p=read(incoming/'protocol.json');require_protocol(p)
    a=read(BASE/'allocation.json');assert a['source_commit']==commit()
    (BASE/'recorded').mkdir();limit=4800
    out={'status':'running','episodes':[],'model_calls':0,'full_task_trials':0,'privileged_geometry_proposer':True}
    started=time.monotonic();active=None
    def interrupted(signum,frame):raise KeyboardInterrupt(f'Calibration interrupted by{signum}')
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,interrupted)
    module=importlib.util.spec_from_file_location('recovery_audit',ROOT/'diagnostics/targeted_grasp_2026-11-12/audit.py')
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
                    check();job=f'tg01-e{o}-{plan}-r{repeat}'
                    cmd=[sys.executable,'-B','scripts/dgx_run.py','--job-id',job,'--image','sim','--gpu','1','--timeout','180',
                         '--kitchen','--readonly-xml','--context-cleanup','--targeted-input',str(incoming)]
                    recorded=BASE/'recorded'/f'e{o}-{plan}'
                    if repeat:cmd+=['--targeted-replay',str(recorded)]
                    cmd+=['diagnostics/targeted_grasp_2026-11-12/worker.py','--origin',str(o),'--plan',plan,'--repeat',str(repeat)]
                    with (BASE/(job+'.stdout.log')).open('x') as stdout,(BASE/(job+'.stderr.log')).open('x') as stderr:
                        active=subprocess.Popen(cmd,cwd=ROOT,stdout=stdout,stderr=stderr)
                        code=active.wait(timeout=min(210,limit-(time.monotonic()-started)))
                    assert code==0,f'Calibration job failed: {job}'
                    active=None
                    row=audit.audit_episode(ROOT,BASE,job,o,plan,repeat);out['episodes'].append(row)
                    assert sum(x['reference_storage_bytes'] for x in out['episodes'])<=p['reference_storage_maximum_bytes']
                    if not repeat:
                        recorded.mkdir();source=ROOT/'outputs/dgx_limits_2026-11-04'/job/'commands.npz';shutil.copyfile(source,recorded/'commands.npz')
                        publish(recorded/'manifest.json',{'origin':o,'plan':plan,'repeat':repeat,'commands_sha256':sha256_file(source),'command_count':row['commands_checked']-96})
                    publish(BASE/(job+'-audited.json'),row)
                    print(json.dumps({'job':job,'completed_episodes':len(out['episodes']),'preclose':row['pose_diagnostics'].get('preclose_screen'),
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
