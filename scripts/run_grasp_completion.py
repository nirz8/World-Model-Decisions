"""Freeze and execute the user-authorized36-trial grasp completion comparison."""
import argparse,gzip,importlib.util,json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.grasp_completion import ORIGINS,PLANS,STREAMS,require_protocol,slots,summarize,continuation_steps
from wmd.pilot_exchange import publish,label
from run_dgx_pilot import Worker as PilotWorker
BASE=ROOT/'outputs/grasp_completion_2026-11-12';RUN=BASE/'full-01';ART=ROOT/'outputs/dgx_limits_2026-11-04'
def read(p):return json.loads(Path(p).read_text())
def clean():assert subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True)==''
def commit():return subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()

def freeze():
    clean();p=read(ROOT/'configs/grasp-completion-2026-11-12.json');require_protocol(p)
    old=ROOT/p['source_grasp_run'];a=read(old/'allocation.json');previous=read(old/'result.json')
    assert previous['status']=='completed' and len(previous['episodes'])==24
    assert all(sha256_file(old/'input'/n)==h for n,h in a['input_sha256'].items())
    BASE.mkdir();RUN.mkdir();incoming=RUN/'input';incoming.mkdir()
    for name in ('prefixes','observations','references','candidates'):shutil.copytree(old/'input'/name,incoming/name)
    shutil.copytree(old/'recorded',incoming/'recorded');publish(incoming/'protocol.json',p)
    for o in ORIGINS:
        for plan in PLANS:
            job=f'tg01-e{o}-{plan}-r0';row=next(x for x in previous['episodes'] if x['job']==job)
            ep=read(ART/job/'episode.json');assert row['calibration_complete'] and ep['actions_executed']==192 and not ep['native_success_observed']
            dest=incoming/'endpoints'/f'e{o}-{plan}';dest.mkdir(parents=True)
            shutil.copytree(ART/job/'terminal',dest/'state')
            obs=f'calib-e{o}-{plan}-192';shutil.copytree(ART/job/ep['observations']['192']['folder'],incoming/'observations'/obs)
            publish(dest/'endpoint.json',{'source_job':job,'observation':obs,'episode_sha256':sha256_file(ART/job/'episode.json'),
                                        'commands_sha256':sha256_file(ART/job/'commands.npz'),'reference_files':ep['references']['terminal']['files']})
            assert sha256_file(incoming/'recorded'/f'e{o}-{plan}'/'commands.npz')==sha256_file(ART/job/'commands.npz')
    original=ROOT/p['source_original_run'];oldr=read(original/'result.json');assert oldr['status']=='completed'
    baseline=[{**x,'cached':True,'source_run':p['source_original_run']} for x in oldr['branches'] if x['plan_steps']==5]
    assert len(baseline)==12 and all(x['completed'] and x['valid_start'] and type(x['success']) is bool for x in baseline)
    publish(RUN/'cached-original.json',{'result_sha256':sha256_file(original/'result.json'),'branches':baseline})
    priors={**a['prior_results_sha256'],str((old/'result.json').relative_to(ROOT)):sha256_file(old/'result.json')}
    assert len(priors)==14 and all(sha256_file(ROOT/n)==h for n,h in priors.items())
    assert all(sha256_file(ROOT/n)==h for n,h in a['preserved_failure_sha256'].items())
    files=subprocess.check_output(['git','ls-files','src','scripts','configs','diagnostics/grasp_completion_2026-11-12','docs/GRASP_COMPLETION_2026-11-12.md'],cwd=ROOT,text=True).splitlines()
    publish(BASE/'allocation.json',{'source_commit':commit(),'source_sha256':{n:sha256_file(ROOT/n) for n in files},
        'input_sha256':{str(n.relative_to(incoming)):sha256_file(n) for n in sorted(incoming.rglob('*')) if n.is_file()},
        'cached_original_sha256':sha256_file(RUN/'cached-original.json'),'prior_results_sha256':priors,
        'preserved_failure_sha256':a['preserved_failure_sha256'],'grasp_source_commit':a['source_commit']})
    for n in ('observations','candidates'):(RUN/n).mkdir()
    print(json.dumps({'frozen':True,'source_commit':commit(),'new_trials':36,'cached_original':12,'previous_results':len(priors)}))

class Worker(PilotWorker):
    def __init__(self,phase,role,row=None):
        self.role=role;session=f'e{row["origin"]}-{row["plan"]}-r{row["repeat"]}' if row else None
        self.job=label(f'gc01-{phase}-model' if role=='model' else f'gc01-{session}-sim')
        self.control=RUN/phase/('model-control' if role=='model' else f'sim-control/{session}')
        self.replies=RUN/phase/('model-replies' if role=='model' else f'sim-replies/{session}')
        self.control.mkdir(parents=True);self.replies.mkdir(parents=True);self.index=0
        cmd=[sys.executable,'-B','scripts/dgx_run.py','--job-id',self.job,'--image','torch' if role=='model' else 'sim',
            '--gpu','2' if role=='model' else '1','--cpu-offset','2' if role=='model' else '0','--timeout','1800' if role=='model' else '700',
            '--completion-root',str(RUN),'--completion-role',role,'--completion-phase',phase]
        if role=='model':cmd+=['--models','--reference','bfloat16','diagnostics/grasp_completion_2026-11-12/model_worker.py']
        else:cmd+=['--kitchen','--readonly-xml','--context-cleanup','--completion-session',session,'diagnostics/grasp_completion_2026-11-12/worker.py',
                  '--seed',str(row['origin']),'--session',session,'--plan',row['plan'],'--stream',str(row['continuation_seed'])]
        self.stdout=(RUN/(self.job+'.stdout.log')).open('x');self.stderr=(RUN/(self.job+'.stderr.log')).open('x')
        self.proc=subprocess.Popen(cmd,cwd=ROOT,stdout=self.stdout,stderr=self.stderr)

def run():
    clean();a=read(BASE/'allocation.json');p=read(RUN/'input/protocol.json');require_protocol(p);assert a['source_commit']==commit()
    out={'status':'running','branches':slots(),'baseline':read(RUN/'cached-original.json')['branches'],
         'model_calls':[],'model_phases':[],'reference_storage_bytes':0,'visual_judge_calls':0}
    deadline=time.monotonic()+p['coordinator_timeout_seconds'];started=time.monotonic();model=sim=None
    def interrupted(s,f):raise KeyboardInterrupt(f'Grasp completion interrupted by{s}')
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,interrupted)
    spec=importlib.util.spec_from_file_location('completion_audit',ROOT/'diagnostics/grasp_completion_2026-11-12/audit.py')
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    def check(inputs=False):
        assert time.monotonic()<deadline
        assert all(sha256_file(ROOT/n)==h for n,h in a['source_sha256'].items())
        assert all(sha256_file(ROOT/n)==h for n,h in a['prior_results_sha256'].items())
        assert all(sha256_file(ROOT/n)==h for n,h in a['preserved_failure_sha256'].items())
        assert sha256_file(RUN/'cached-original.json')==a['cached_original_sha256']
        if inputs:assert all(sha256_file(RUN/'input'/n)==h for n,h in a['input_sha256'].items())
    events=(RUN/'events.jsonl').open('x')
    def event(x):x['elapsed_seconds']=time.monotonic()-started;events.write(json.dumps(x)+'\n');events.flush();print(json.dumps(x),flush=True)
    try:
        os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4]);check(True)
        for o in ORIGINS:
            for plan in PLANS:
                phase=f'e{o}-{plan}';check(True);model=Worker(phase,'model');ready=model.ready()
                out['model_phases'].append({'phase':phase,'job':model.job});event({'event':'model_ready','phase':phase,'load_seconds':ready['load_seconds']})
                phase_calls=0
                for row in [x for x in out['branches'] if x['origin']==o and x['plan']==plan]:
                    sim=Worker(phase,'simulator',row);row.update(status='started',sim_job=sim.job);obs=sim.ready()
                    assert obs['total_actions']==192 or obs['success']
                    row['admissions']=obs['admissions'];row['valid_start']=all(x['development_admitted'] for x in row['admissions'].values())
                    assert row['valid_start']
                    while not obs['terminal']:
                        check();assert len(out['model_calls'])<936 and phase_calls<78
                        name=f'continue{len(out["model_calls"])+1:05d}'
                        ans=model.ask({'kind':'generate','observation':obs['observation'],'candidate':name,'seed':row['continuation_seed'],'denoising_steps':5,'purpose':'continuation'})
                        m=ans['manifest'];assert m['input_digest']==obs['observation_manifest']['digest'] and m['seed']==row['continuation_seed']
                        out['model_calls'].append({**ans,'phase':phase,'session':sim.job,'observation':obs['observation']});phase_calls+=1
                        obs=sim.ask({'kind':'step','candidate':ans['candidate'],'candidate_input_digest':m['input_digest'],
                                     'current_input_digest':obs['observation_manifest']['digest'],'steps':continuation_steps(obs['total_actions'])})
                    sim.close();assert read(ROOT/'outputs/jobs'/sim.job/'result.json')['state']=='succeeded'
                    checked=audit.audit_episode(ROOT,RUN,row['sim_job'],o,plan,row['continuation_seed'],out['model_calls'])
                    row.update(status='finished',completed=True,success=checked['success'],actions=checked['commands_checked'],audit=checked)
                    out['reference_storage_bytes']+=checked['reference_storage_bytes'];assert out['reference_storage_bytes']<=p['reference_storage_maximum_bytes']
                    sim=None;publish(RUN/(row['sim_job']+'-finished.json'),row)
                    event({'event':'branch_finished',**{k:row[k] for k in ('origin','plan','repeat','success','actions')}})
                model.close();assert read(ROOT/'outputs/jobs'/model.job/'result.json')['state']=='succeeded';model=None
                event({'event':'model_closed','phase':phase,'queries':phase_calls})
        check(True);out.update(status='completed',summary=summarize(out['branches'],out['baseline']))
    except BaseException as exc:out.update(status='incomplete',error=repr(exc));raise
    finally:
        for w in (sim,model):
            if w:
                try:w.close()
                except Exception as exc:out.setdefault('cleanup_errors',[]).append(repr(exc))
        out['seconds']=time.monotonic()-started;publish(RUN/'result.json',out);events.close()

if __name__=='__main__':
    q=argparse.ArgumentParser();q.add_argument('--freeze',action='store_true');q.add_argument('--run',action='store_true');args=q.parse_args()
    assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005 and args.freeze!=args.run
    freeze() if args.freeze else run()
