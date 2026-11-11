"""Four new reset seeds; fixed proposals and full paired outcome inventory."""
import gzip,json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.core import digest
from wmd.pilot_exchange import publish,label
from wmd.independent_cases import ORIGINS,PLANS,STREAMS,require_protocol,slots,validate_prefix,summarize
from wmd.coffee_qualification import require_observation,validate_trace
from wmd.comparison import admit_start
from run_dgx_pilot import Worker as PilotWorker
from run_coffee_plan_comparison import state
ART=ROOT/'outputs/dgx_limits_2026-11-04'
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
class Worker(PilotWorker):
    def __init__(self,run,phase,role,row=None,prefix=False):
        self.role=role;session=(f'e{row["origin"]}-prefix' if prefix else f'e{row["origin"]}-p{row["plan_steps"]}-r{row["repeat"]}') if row else None
        self.job=label(f'ic01-{phase}-model' if role=='model' else f'ic01-{session}-sim')
        self.control=run/phase/('model-control' if role=='model' else f'sim-control/{session}')
        self.replies=run/phase/('model-replies' if role=='model' else f'sim-replies/{session}')
        self.control.mkdir(parents=True);self.replies.mkdir(parents=True);self.index=0
        timeout=(600 if phase.endswith('prefix') else 1800) if role=='model' else 700
        cmd=[sys.executable,'-B','scripts/dgx_run.py','--job-id',self.job,'--image','torch' if role=='model' else 'sim',
             '--gpu','2' if role=='model' else '1','--cpu-offset','2' if role=='model' else '0','--timeout',str(timeout),
             '--independent-root',str(run),'--independent-role',role,'--independent-phase',phase]
        if role=='model':cmd+=['--models','--reference','bfloat16','diagnostics/independent_cases_2026-11-11/model_worker.py']
        else:
            cmd+=['--kitchen','--readonly-xml','--context-cleanup','--independent-session',session,
                  'diagnostics/independent_cases_2026-11-11/'+('prefix_worker.py' if prefix else 'branch_worker.py'),
                  'simulator','--seed',str(row['origin']),'--session',session]
            cmd+=['--layout','1','--style','1'] if prefix else ['--arm','full32','--candidate-seed','195','--stream',str(row['continuation_seed'])]
        self.stdout=(run/(self.job+'.stdout.log')).open('x');self.stderr=(run/(self.job+'.stderr.log')).open('x')
        self.proc=subprocess.Popen(cmd,cwd=ROOT,stdout=self.stdout,stderr=self.stderr)

def main():
    def interrupted(s,f):raise KeyboardInterrupt(f'Independent comparison interrupted by{s}')
    for s in (signal.SIGINT,signal.SIGTERM):signal.signal(s,interrupted)
    assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
    assert not subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip()
    p=read(ROOT/'configs/independent-cases-2026-11-11.json');require_protocol(p)
    base=ROOT/'outputs/independent_cases_2026-11-11';run=base/'indep-01';run.mkdir(parents=True)
    for n in ('observations','candidates','prefixes','references'):(run/n).mkdir()
    source=subprocess.check_output(['git','ls-files','src','scripts','configs','diagnostics/independent_cases_2026-11-11','docs/INDEPENDENT_CASES_2026-11-11.md'],cwd=ROOT,text=True).splitlines()
    frozen={n:sha256_file(ROOT/n) for n in source};deadline=time.time()+p['collection_timeout_seconds']
    publish(run/'run.json',{'protocol':p,'frozen_files':frozen,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'absolute_execution_deadline_epoch':deadline})
    report={'status':'running','origins':{},'branches':slots(),'model_calls':[],'model_phases':[],'reference_storage_bytes':0}
    events=(run/'events.jsonl').open('x');start=time.monotonic();model=sim=None
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
    def event(x):
        x['elapsed_seconds']=time.monotonic()-start;events.write(json.dumps(x,allow_nan=False)+'\n');events.flush();print(json.dumps(x),flush=True)
    def check():
        assert time.time()<deadline,'Coordinator deadline'
        assert all(sha256_file(ROOT/n)==h for n,h in frozen.items()),'Frozen source changed'
    def start_model(phase):
        w=Worker(run,phase,'model')
        try:ready=w.ready()
        except BaseException:w.close();raise
        report['model_phases'].append({'phase':phase,'job':w.job});event({'event':'model_ready','phase':phase,'seconds':ready['load_seconds']});return w
    def close_model(w,phase):
        w.close();assert read(ROOT/'outputs/jobs'/w.job/'result.json')['state']=='succeeded'
        assert sum(x['phase']==phase for x in report['model_calls'])<=100
        event({'event':'model_closed','phase':phase})
    def generate(obs,name,seed,steps,purpose,phase,session=None):
        check();assert len(report['model_calls'])<752
        r=model.ask({'kind':'generate','observation':obs['observation'],'candidate':name,'seed':seed,'denoising_steps':steps,'purpose':purpose})
        assert r['manifest']['input_digest']==obs['observation_manifest']['digest'] and r['manifest']['seed']==seed
        assert r['manifest']['runtime_profile'].get('joint_denoising_steps',5)==steps
        report['model_calls'].append({**r,'phase':phase,'session':session,'observation':obs['observation']});return r
    def close_sim(w,row,complete=True):
        w.close();ep=read(ART/w.job/'episode.json');ss=lines(ART/w.job/'steps.jsonl');tt=lines(ART/w.job/'task-trace.jsonl')
        assert read(ROOT/'outputs/jobs'/w.job/'result.json')['state']=='succeeded'
        report['reference_storage_bytes']+=ep['reference_storage_bytes'];assert report['reference_storage_bytes']<=p['reference_storage_maximum_bytes']
        if complete:row['trace_audit']=validate_trace(ss,tt,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step'])
        row.update(sim_job=w.job,actions=len(ss));return ep,ss
    try:
        for o in ORIGINS:
            check();phase=f'e{o}-prefix';info={'origin':o,'eligible':False};report['origins'][str(o)]=info
            sim=Worker(run,phase,'simulator',{'origin':o},True);obs=sim.ready();initial=obs.copy();require_observation(obs['observation_manifest'],o,1,1,0)
            model=start_model(phase)
            for i in range(6):
                proposal=generate(obs,f'e{o}-prefix{i+1:02d}',195,5,'prefix',phase)
                obs=sim.ask({'kind':'step','candidate':proposal['candidate'],'current_input_digest':obs['observation_manifest']['digest'],'steps':16})
                if obs['terminal']:break
            if obs['success']:
                info.update(reason='native_success_during_prefix',prefix_actions=obs['total_actions'])
                ep,ss=close_sim(sim,info,True);sim=None;close_model(model,phase);model=None
                for r in report['branches']:
                    if r['origin']==o:r.update(status='unavailable_prefix_success',ineligibility_reason=info['reason'])
                event({'event':'prefix_success_no_replacement','origin':o});continue
            assert obs['total_actions']==96;require_observation(obs['observation_manifest'],o,1,1,96)
            ep,ss=close_sim(sim,info,False);sim=None;assert len(ss)==96 and not ep['completed'] and ep['success'] is None
            actions=[x['actual_action'][:7] for x in ss]
            assert len(ep['chunks'])==6 and all(len(x['steps'])==16 for x in ep['chunks'])
            for i,c in enumerate(ep['chunks']):
                assert c['candidate']==f'e{o}-prefix{i+1:02d}' and c['total_actions']==16*(i+1)
            prefix={'origin':o,'decision_action_index':96,'actions':actions,'actions_sha256':digest(actions),
                    'initial_observation':initial['observation'],'decision_observation':obs['observation'],
                    'decision_input_digest':obs['observation_manifest']['digest'],'source_chunks':[x['candidate'] for x in ep['chunks']]}
            validate_prefix(prefix,o);publish(run/'prefixes'/f'origin{o}.json',prefix)
            for count,n in ((0,'initial'),(96,'decision')):
                dest=run/'references'/f'origin{o}'/n;dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copytree(ART/info['sim_job']/'references'/f'after{count:04d}',dest)
            info.update(eligible=True,anchor_observation=obs['observation'],anchor_manifest=obs['observation_manifest'],plans={})
            for pl in PLANS:info['plans'][str(pl)]=generate(obs,f'e{o}-plan{pl}',195,pl,f'proposal{pl}',phase)
            publish(run/f'e{o}-frozen-plans.json',info);close_model(model,phase);model=None
            event({'event':'new_plans_frozen','origin':o})
            for pl in PLANS:
                phase=f'e{o}-p{pl}';model=start_model(phase)
                for row in [x for x in report['branches'] if x['origin']==o and x['plan_steps']==pl]:
                    check();sim=Worker(run,phase,'simulator',row);obs=sim.ready();b=ART/sim.job
                    initial_check=admit_start(*state(run/'references'/f'origin{o}'/'initial'),*state(b/'initial'),obs['initial_image_comparison'],p)
                    decision_check=admit_start(*state(run/'references'/f'origin{o}'/'decision'),*state(b/'decision'),obs['image_comparison'],p)
                    row.update(status='started',phase=phase,sim_job=sim.job,reset_check=initial_check,decision_check=decision_check,
                               valid_start=initial_check['development_admitted'] and decision_check['development_admitted'])
                    assert row['valid_start'] and obs['total_actions']==96 and not obs['success'],'Replay start admission failed'
                    proposal=info['plans'][str(pl)]
                    obs=sim.ask({'kind':'step','candidate':proposal['candidate'],'candidate_input_digest':proposal['manifest']['input_digest'],
                                 'current_input_digest':obs['observation_manifest']['digest'],'steps':32})
                    while not obs['terminal']:
                        proposal=generate(obs,f'continuation{len(report["model_calls"])+1:05d}',row['continuation_seed'],5,'continuation',phase,sim.job)
                        obs=sim.ask({'kind':'step','candidate':proposal['candidate'],'candidate_input_digest':proposal['manifest']['input_digest'],
                                     'current_input_digest':obs['observation_manifest']['digest'],'steps':min(16,600-obs['total_actions'])})
                    ep,ss=close_sim(sim,row,True);sim=None
                    assert [x['actual_action'][:7] for x in ss[:96]]==actions
                    row.update(status='finished',success=ep['success'],completed=ep['completed'],nominal32_receipt=ep['nominal32_receipt'])
                    publish(run/f'{row["sim_job"]}-finished.json',row)
                    event({'event':'branch_finished',**{k:row[k] for k in ('origin','plan_steps','repeat','success','actions')}})
                close_model(model,phase);model=None
        report.update(status='completed',summary=summarize(report['branches'],report['origins']))
    except BaseException as exc:report.update(status='incomplete',error=repr(exc));raise
    finally:
        for w in (sim,model):
            if w:
                try:w.close()
                except Exception as exc:report.setdefault('cleanup_errors',[]).append(repr(exc))
        report['seconds']=time.monotonic()-start;publish(run/'result.json',report);events.close()
if __name__=='__main__':main()
