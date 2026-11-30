"""Freeze and execute the bounded same-followup release/future comparison."""
import argparse,gzip,importlib.util,json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import publish
from wmd.recovery_calibration import read_commands
from wmd.release_comparison import ORIGINS,GRASPS,PLANS,case_id,candidate_order,tail_actions,write_actions,slots,require_protocol
BASE=ROOT/'outputs/release_comparison_2026-11-15';ART=ROOT/'outputs/dgx_limits_2026-11-04'
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def commit():return subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
def clean():assert subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True)==''

def freeze():
    clean();p=read(ROOT/'configs/release-comparison-2026-11-15.json');require_protocol(p)
    old=ROOT/'outputs/placement_repair_2026-11-15';release=ROOT/'outputs/placement_release_2026-11-15';a=read(release/'allocation.json')
    assert read(old/'result.json')['status']==read(release/'result.json')['status']=='completed'
    assert read(old/'report-closure.json')['all_28_owned_jobs_terminal']
    priors={**a['prior_results_sha256'],'outputs/placement_release_2026-11-15/result.json':sha256_file(release/'result.json')}
    assert len(priors)==17 and all(sha256_file(ROOT/n)==h for n,h in priors.items())
    assert all(sha256_file(ROOT/n)==h for n,h in a['preserved_failure_sha256'].items())
    BASE.mkdir();incoming=BASE/'input';public=BASE/'source-input';incoming.mkdir();public.mkdir();(public/'observations').mkdir();cases=[]
    for origin in ORIGINS:
        for grasp in GRASPS:
            cid=case_id(origin,grasp);job=f'pr01-{cid}-r0';src=ART/job;e=read(src/'episode.json');ss=lines(src/'steps.jsonl');assert e['completed'] and e['actions_executed']>=384
            prefix=read(old/'input/prefixes'/f'origin{origin}.json');assert [x['actual_action'][:7] for x in ss[:96]]==prefix['actions']
            assert [x['actual_action'][:7] for x in ss[96:192]]==read_commands(old/'input/recorded'/cid/'commands.npz',96)
            assert [x['actual_action'][:7] for x in ss[192:384]]==read_commands(src/'commands.npz',e['actions_executed']-192)[:192]
            dest=incoming/'cases'/cid;dest.mkdir(parents=True)
            for count in (0,96,192,384):
                ref=dest/'references'/str(count);ref.mkdir(parents=True);shutil.copytree(src/'states'/str(count),ref/'state');shutil.copytree(src/e['observations'][str(count)]['folder'],ref/'observation')
            with gzip.open(src/'states/384/initial-private-state.json.gz','rt') as f:private=json.load(f)
            frame=private['controllers']['0:right']['origin_ori'];outward=e['frozen_geometry']['outward']
            write_actions(dest/'prefix.npz',[x['actual_action'][:7] for x in ss[:384]]);write_actions(dest/'tail.npz',tail_actions(outward,frame))
            obs=e['observations']['384']['manifest'];shutil.copytree(src/e['observations']['384']['folder'],public/'observations'/cid)
            publish(dest/'manifest.json',{'id':cid,'origin':origin,'grasp':grasp,'source_job':job,'source_episode_sha256':sha256_file(src/'episode.json'),
                'source_steps_sha256':sha256_file(src/'steps.jsonl'),'source_actual_actions':[x['actual_action'] for x in ss[:384]],'prefix_sha256':sha256_file(dest/'prefix.npz'),
                'tail_sha256':sha256_file(dest/'tail.npz'),'outward':outward,'controller_frame':frame,'decision_input_digest':obs['digest']})
            cases.append({'id':cid,'origin':origin,'grasp':grasp,'observation':cid,'input_digest':obs['digest'],'candidate_order':candidate_order(cid)})
    statsfile=ROOT/'outputs/grasp_approaches_2026-11-12/source-input/action-stats.json';assert sha256_file(statsfile)=='5b9882c8fcf6a0ea623965a3c7adfd628f6972c962ebcab665a07198a5d6db87'
    stats=read(statsfile);publish(public/'action-stats.json',{k:stats[k] for k in ('actions_min','actions_max','proprio_min','proprio_max')})
    publish(public/'pack.json',{'schema':'wmd.release-comparison-source.v1','cases':cases});publish(incoming/'protocol.json',p)
    files=subprocess.check_output(['git','ls-files','src','scripts','configs','diagnostics/release_comparison_2026-11-15','docs/RELEASE_COMPARISON_2026-11-15.md'],cwd=ROOT,text=True).splitlines()
    publish(BASE/'allocation.json',{'source_commit':commit(),'source_sha256':{n:sha256_file(ROOT/n) for n in files},'protocol_sha256':sha256_file(ROOT/'configs/release-comparison-2026-11-15.json'),
        'input_sha256':{str(f.relative_to(incoming)):sha256_file(f) for f in sorted(incoming.rglob('*')) if f.is_file()},
        'source_input_sha256':{str(f.relative_to(public)):sha256_file(f) for f in sorted(public.rglob('*')) if f.is_file()},'prior_results_sha256':priors,'preserved_failure_sha256':a['preserved_failure_sha256'],'original_action_stats_sha256':sha256_file(statsfile)})
    print(json.dumps({'frozen':True,'source_commit':commit(),'states':8,'new_trials':16,'exact_replay_controls':2,'generation_limit':346,'prior_results':len(priors)}))

class Runner:
    def __init__(self,stage,cmd):
        self.stage=stage;self.so=(BASE/'logs'/(stage+'.stdout.log')).open('x');self.se=(BASE/'logs'/(stage+'.stderr.log')).open('x')
        self.proc=subprocess.Popen(cmd,cwd=ROOT,stdout=self.so,stderr=self.se)
    def wait(self,deadline):
        code=self.proc.wait(timeout=max(1,deadline-time.monotonic()));self.so.close();self.se.close();assert code==0,f'Owned stage failed: {self.stage}'
    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:raise RuntimeError('Owned launcher did not clean up within30s')

def run():
    clean();a=read(BASE/'allocation.json');cfg=read(BASE/'input/protocol.json');require_protocol(cfg);assert a['source_commit']==commit()
    (BASE/'logs').mkdir();(BASE/'collection').mkdir();(BASE/'collection/endpoints').mkdir();out={'status':'running','model_stages':[],'episodes':[],'generation_calls':0,'cpu_jobs':[]};started=time.monotonic();deadline=started+10800;active=[]
    events=(BASE/'events.jsonl').open('x')
    def event(x):x['elapsed_seconds']=time.monotonic()-started;events.write(json.dumps(x)+'\n');events.flush();print(json.dumps(x),flush=True)
    def check(inputs=False):
        assert time.monotonic()<deadline
        for key in ('source_sha256','prior_results_sha256','preserved_failure_sha256'):assert all(sha256_file(ROOT/n)==h for n,h in a[key].items())
        if inputs:
            assert all(sha256_file(BASE/'input'/n)==h for n,h in a['input_sha256'].items())
            assert all(sha256_file(BASE/'source-input'/n)==h for n,h in a['source_input_sha256'].items())
    def interrupted(s,f):raise KeyboardInterrupt(f'Release comparison interrupted by{s}')
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,interrupted)
    spec=importlib.util.spec_from_file_location('release_audit',ROOT/'diagnostics/release_comparison_2026-11-15/audit.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    def launch(stage):
        check(True);w=Runner(stage,[sys.executable,'-B','scripts/run_release_evidence_dgx.py','--stage',stage]);active.append(w);event({'event':'stage_started','stage':stage});return w
    def finish(w):w.wait(deadline);active.remove(w);check()
    try:
        pre=launch('preflight');finish(pre);assert read(BASE/'preflight/report.json')['cuda_initialized'] is False;out['cpu_jobs'].append('rc01-preflight');event({'event':'cpu_action_contract_passed'})
        for pair in ((218,219),(220,221)):
            workers=[launch(f'prepare-e{o}') for o in pair]
            for w,o in zip(workers,pair):
                finish(w);checked=audit.audit_model(ROOT,BASE,'prepare',o);out['model_stages'].append(checked);out['generation_calls']+=checked['generation_calls'];event({'event':'predictions_prepared','origin':o,'calls':checked['generation_calls']})
        assert out['generation_calls']==202
        (BASE/'plans').mkdir();hashes={}
        for o in ORIGINS:
            folder=BASE/f'prepare-e{o}'
            for f in sorted(folder.rglob('*')):
                if f.is_file():hashes[str(f.relative_to(BASE))]=sha256_file(f)
            for cid in read(folder/'completed.json')['cases']:
                for plan in PLANS:shutil.copytree(folder/'candidates'/(cid+'-'+plan),BASE/'plans'/(cid+'-'+plan))
        publish(BASE/'sealed-prepare.json',{'source_commit':commit(),'all_predictions_precede_all_new_outcomes':True,'prepared_sha256':hashes,'plans_sha256':{str(f.relative_to(BASE/'plans')):sha256_file(f) for f in sorted((BASE/'plans').rglob('*')) if f.is_file()}})
        event({'event':'all_action_conditions_predictions_and_native_scores_sealed','calls':202})
        for slot in slots():
            check(True);cid=case_id(slot['origin'],slot['grasp']);job=f'rc01-{cid}-{slot["plan"]}-r{slot["repeat"]}'
            cmd=[sys.executable,'-B','scripts/dgx_run.py','--job-id',job,'--image','sim','--gpu','1','--timeout','240','--kitchen','--readonly-xml','--context-cleanup','--rc-input',str(BASE/'input'),'--rc-plans',str(BASE/'plans'),
                 'diagnostics/release_comparison_2026-11-15/sim_worker.py','--origin',str(slot['origin']),'--grasp',slot['grasp'],'--plan',slot['plan'],'--repeat',str(slot['repeat'])]
            w=Runner(job,cmd);active.append(w);event({'event':'branch_started',**slot,'job':job});finish(w)
            row=audit.audit_episode(ROOT,BASE,job,slot);out['episodes'].append(row);assert sum(x['reference_storage_bytes'] for x in out['episodes'])<=1073741824
            if not slot['repeat'] and row['nominal416_available']:
                ep=read(ART/job/'episode.json');shutil.copytree(ART/job/ep['observations']['416']['folder'],BASE/'collection/endpoints'/(cid+'-'+slot['plan']))
            publish(BASE/'collection'/(job+'-audited.json'),row);event({'event':'branch_finished',**slot,'success':row['success'],'actions':row['commands_checked'],'nominal416':row['nominal416_available']})
        publish(BASE/'collection/result.json',{'status':'completed','episodes':out['episodes'],'source_commit':commit(),'all_predictions_sealed_before_outcomes':True})
        pre=launch('preprocess');finish(pre);out['cpu_jobs'].append('rc01-preprocess');assert read(BASE/'preprocess/report.json')['cuda_initialized'] is False
        primary=[x for x in out['episodes'] if not x['repeat']];opportunities=[]
        for origin in ORIGINS:
            for grasp in GRASPS:
                rr=[x for x in primary if x['origin']==origin and x['grasp']==grasp];assert len(rr)==2
                if rr[0]['success']!=rr[1]['success']:opportunities.append(case_id(origin,grasp))
        out['utility_informative_cases']=opportunities
        eligible={x['origin'] for x in read(BASE/'preprocess/input/pack.json')['cases']}
        if opportunities:
            for pair in ((218,219),(220,221)):
                origins=[o for o in pair if o in eligible];workers=[launch(f'post-e{o}') for o in origins]
                for w,o in zip(workers,origins):
                    finish(w);checked=audit.audit_model(ROOT,BASE,'post',o);out['model_stages'].append(checked);out['generation_calls']+=checked['generation_calls'];event({'event':'actual_and_bridge_scores_completed','origin':o,'calls':checked['generation_calls']})
        else:event({'event':'post_scoring_skipped','reason':'No measured within-case native utility differences; all predictions and outcomes retained'})
        assert out['generation_calls']<=346;check(True)
        frozen=read(BASE/'sealed-prepare.json');assert all(sha256_file(BASE/n)==h for n,h in frozen['prepared_sha256'].items())
        assert all(sha256_file(BASE/'plans'/n)==h for n,h in frozen['plans_sha256'].items());out['status']='completed'
    except BaseException as exc:out.update(status='incomplete',error=repr(exc));raise
    finally:
        for w in active:
            try:w.stop()
            except Exception as exc:out.setdefault('cleanup_errors',[]).append(repr(exc))
        out['seconds']=time.monotonic()-started;publish(BASE/'result.json',out);events.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--freeze',action='store_true');p.add_argument('--run',action='store_true');a=p.parse_args()
    assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005 and a.freeze!=a.run
    freeze() if a.freeze else run()
