"""Freeze and run nine bounded release-gate diagnostics."""
import argparse,importlib.util,json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import publish
from wmd.placement_repair import ORIGINS,PLANS
from wmd.placement_release import require_protocol
BASE=ROOT/'outputs/placement_release_2026-11-15'
def read(p):return json.loads(Path(p).read_text())
def commit():return subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
def clean():assert subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True)==''

def freeze():
    clean();p=read(ROOT/'configs/placement-release-2026-11-15.json');require_protocol(p)
    old=ROOT/'outputs/placement_repair_2026-11-15';a=read(old/'allocation.json');prior=read(old/'result.json')
    assert prior['status']=='completed' and len(prior['episodes'])==16
    assert read(ROOT/'outputs/jobs/placement-repair-20261115-01/result.json')['state']=='succeeded'
    assert all(sha256_file(old/'input'/n)==h for n,h in a['input_sha256'].items())
    BASE.mkdir();shutil.copytree(old/'input',BASE/'input');(BASE/'input/protocol.json').unlink();publish(BASE/'input/protocol.json',p)
    for origin in ORIGINS:
        for plan in PLANS:
            job=f'pr01-e{origin}-{plan}-r0';folder=ROOT/'outputs/dgx_limits_2026-11-04'/job
            ep=read(folder/'episode.json');ss=[json.loads(x) for x in (folder/'steps.jsonl').read_text().splitlines()]
            assert ep['completed'] and ep['actions_executed']>=384 and '384' in ep['observations']
            dest=BASE/'input/carry384'/f'e{origin}-{plan}';dest.mkdir(parents=True)
            shutil.copytree(folder/'states/384',dest/'state');shutil.copytree(folder/ep['observations']['384']['folder'],dest/'observation')
            publish(dest/'prefix.json',{'source_job':job,'source_episode_sha256':sha256_file(folder/'episode.json'),'actual_actions':[x['actual_action'] for x in ss[:384]]})
    priors={**a['prior_results_sha256'],'outputs/placement_repair_2026-11-15/result.json':sha256_file(old/'result.json')}
    assert len(priors)==16 and all(sha256_file(ROOT/n)==h for n,h in priors.items())
    assert all(sha256_file(ROOT/n)==h for n,h in a['preserved_failure_sha256'].items())
    files=subprocess.check_output(['git','ls-files','src','scripts','configs','diagnostics/placement_release_2026-11-15','docs/PLACEMENT_RELEASE_2026-11-15.md'],cwd=ROOT,text=True).splitlines()
    incoming=BASE/'input';publish(BASE/'allocation.json',{'source_commit':commit(),'source_sha256':{n:sha256_file(ROOT/n) for n in files},
       'input_sha256':{str(n.relative_to(incoming)):sha256_file(n) for n in sorted(incoming.rglob('*')) if n.is_file()},
       'prior_results_sha256':priors,'preserved_failure_sha256':a['preserved_failure_sha256']})
    print(json.dumps({'frozen':True,'source_commit':commit(),'jobs':9,'previous_results':len(priors)}))

def run():
    clean();a=read(BASE/'allocation.json');p=read(BASE/'input/protocol.json');require_protocol(p);assert a['source_commit']==commit()
    (BASE/'recorded').mkdir();started=time.monotonic();active=None;out={'status':'running','episodes':[],'model_calls':0}
    def interrupted(s,f):raise KeyboardInterrupt(f'Placement interrupted by{s}')
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,interrupted)
    spec=importlib.util.spec_from_file_location('placement_audit',ROOT/'diagnostics/placement_release_2026-11-15/audit.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    def check():
        assert time.monotonic()-started<2500
        for key in ('source_sha256','prior_results_sha256','preserved_failure_sha256'):
            assert all(sha256_file(ROOT/n)==h for n,h in a[key].items())
        assert all(sha256_file(BASE/'input'/n)==h for n,h in a['input_sha256'].items())
    try:
        for origin in ORIGINS:
            for plan in PLANS:
                for repeat in ((0,1) if (origin,plan)==(218,'body_target') else (0,)):
                    check();job=f'pr02-e{origin}-{plan}-r{repeat}';recorded=BASE/'recorded'/f'e{origin}-{plan}'
                    cmd=[sys.executable,'-B','scripts/dgx_run.py','--job-id',job,'--image','sim','--gpu','1','--timeout','240',
                         '--kitchen','--readonly-xml','--context-cleanup','--release-input',str(BASE/'input')]
                    if repeat:cmd+=['--release-replay',str(recorded)]
                    cmd+=['diagnostics/placement_release_2026-11-15/worker.py','--origin',str(origin),'--plan',plan,'--repeat',str(repeat)]
                    with (BASE/(job+'.stdout.log')).open('x') as so,(BASE/(job+'.stderr.log')).open('x') as se:
                        active=subprocess.Popen(cmd,cwd=ROOT,stdout=so,stderr=se);code=active.wait(timeout=min(270,2500-(time.monotonic()-started)))
                    assert code==0,f'Placement job failed: {job}';active=None
                    row=audit.audit_episode(ROOT,BASE,job,origin,plan,repeat);out['episodes'].append(row)
                    assert sum(x['reference_storage_bytes'] for x in out['episodes'])<=p['reference_storage_maximum_bytes']
                    if not repeat:
                        recorded.mkdir();source=ROOT/'outputs/dgx_limits_2026-11-04'/job/'commands.npz';shutil.copyfile(source,recorded/'commands.npz')
                        publish(recorded/'manifest.json',{'origin':origin,'plan':plan,'commands_sha256':sha256_file(source),'command_count':row['commands_checked']-192})
                    publish(BASE/(job+'-audited.json'),row)
                    print(json.dumps({'job':job,'completed':len(out['episodes']),'success':row['success'],'actions':row['commands_checked'],
                                      'release':row['release_index'],'tilt':row['final_tilt_degrees'],'seconds':time.monotonic()-started}),flush=True)
        check();out['status']='completed'
    except BaseException as exc:out.update(status='incomplete',error=repr(exc));raise
    finally:
        if active is not None and active.poll() is None:
            active.terminate()
            try:active.wait(timeout=30)
            except subprocess.TimeoutExpired:out['cleanup_error']='Owned launcher did not clean up within30s'
        out['seconds']=time.monotonic()-started;publish(BASE/'result.json',out)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--freeze',action='store_true');p.add_argument('--run',action='store_true');a=p.parse_args()
    assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005 and a.freeze!=a.run
    freeze() if a.freeze else run()
