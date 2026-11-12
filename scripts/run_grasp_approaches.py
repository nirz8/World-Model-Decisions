"""Reuse fixed starts/baselines, audit endpoint controls, execute36 altered plans."""
import json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.grasp_approaches import ORIGINS,PLANS,NEW_PLANS,STREAMS,require_protocol,slots,summarize,validate_prefix
from wmd.pilot_exchange import publish,label
from wmd.coffee_qualification import validate_trace
from wmd.comparison import admit_start
from wmd.coffee_sampling import legal_delta
from wmd.pilot_rules import max_numeric_difference,without_images
from run_dgx_pilot import Worker as PilotWorker
from run_coffee_plan_comparison import state
ART=ROOT/'outputs/dgx_limits_2026-11-04'
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
class Worker(PilotWorker):
    def __init__(self,run,phase,role,row=None):
        self.role=role;session=f'e{row["origin"]}-{row["plan"]}-r{row["repeat"]}' if row else None
        self.job=label(f'ga01-{phase}-model' if role=='model' else f'ga01-{session}-sim')
        self.control=run/phase/('model-control' if role=='model' else f'sim-control/{session}');self.replies=run/phase/('model-replies' if role=='model' else f'sim-replies/{session}')
        self.control.mkdir(parents=True);self.replies.mkdir(parents=True);self.index=0
        cmd=[sys.executable,'-B','scripts/dgx_run.py','--job-id',self.job,'--image','torch' if role=='model' else 'sim',
            '--gpu','2' if role=='model' else '1','--cpu-offset','2' if role=='model' else '0','--timeout','1800' if role=='model' else '700',
            '--approach-root',str(run),'--approach-role',role,'--approach-phase',phase]
        if role=='model':cmd+=['--models','--reference','bfloat16','diagnostics/grasp_approaches_2026-11-12/model_worker.py']
        else:cmd+=['--kitchen','--readonly-xml','--context-cleanup','--approach-session',session,'diagnostics/grasp_approaches_2026-11-12/branch_worker.py','simulator','--seed',str(row['origin']),'--session',session,'--arm','full32','--candidate-seed','195','--stream',str(row['continuation_seed'])]
        self.stdout=(run/(self.job+'.stdout.log')).open('x');self.stderr=(run/(self.job+'.stderr.log')).open('x')
        self.proc=subprocess.Popen(cmd,cwd=ROOT,stdout=self.stdout,stderr=self.stderr)
def main():
    def interrupted(s,f):raise KeyboardInterrupt(f'Grasp comparison interrupted by{s}')
    for s in (signal.SIGINT,signal.SIGTERM):signal.signal(s,interrupted)
    assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
    assert not subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip()
    p=read(ROOT/'configs/grasp-approaches-2026-11-12.json');require_protocol(p);base=ROOT/'outputs/grasp_approaches_2026-11-12';old=ROOT/p['source_run'];oldr=read(old/'result.json');assert oldr['status']=='completed'
    allocation=read(base/'allocation.json');assert all(sha256_file(ROOT/n)==h for n,h in allocation['source_sha256'].items())
    run=base/'grasp-01';run.mkdir()
    for n in ('observations','candidates','prefixes','references'):(run/n).mkdir()
    def copy(folder,name):
        dest=run/folder/name
        if not dest.exists():shutil.copytree(old/folder/name,dest)
    report={'status':'running','origins':{},'new_branches':slots(),'baseline':[],'controls':[],'model_calls':[],'model_phases':[],'reference_storage_bytes':0}
    # All four proposal jobs must finish before any new simulator execution.
    for o in ORIGINS:
        prep=read(base/f'prepare-e{o}/completed.json');assert prep['status']=='completed' and prep['generation_calls']==25
        prefix=read(old/'prefixes'/f'origin{o}.json');validate_prefix(prefix,o);publish(run/'prefixes'/f'origin{o}.json',prefix)
        for name in (prefix['initial_observation'],prefix['decision_observation']):copy('observations',name)
        for name in prefix['source_chunks']:copy('candidates',name)
        shutil.copytree(old/'references'/f'origin{o}',run/'references'/f'origin{o}')
        info={'origin':o,'anchor_observation':prefix['decision_observation'],'anchor_manifest':read(run/'observations'/prefix['decision_observation']/'manifest.json'),'plans':prep['plans']};report['origins'][str(o)]=info
        for plan,d in prep['plans'].items():shutil.copytree(base/f'prepare-e{o}/candidates'/d['candidate'],run/'candidates'/d['candidate'])
        for row in oldr['branches']:
            if row['origin']!=o or row['plan_steps']!=5:continue
            receipt=row['nominal32_receipt'];assert row['status']=='finished' and receipt
            copy('observations',receipt['observation'])
            report['baseline'].append({**row,'plan':'base','source_run':p['source_run'],'cached':True})
    assert len(report['baseline'])==12
    deadline=time.time()+p['collection_timeout_seconds'];frozen=allocation['source_sha256']
    prepared_hashes={str(f.relative_to(base)):sha256_file(f) for o in ORIGINS for f in sorted((base/f'prepare-e{o}').rglob('*')) if f.is_file()}
    publish(run/'run.json',{'protocol':p,'frozen_files':frozen,'prepared_sha256':prepared_hashes,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'absolute_execution_deadline_epoch':deadline})
    events=(run/'events.jsonl').open('x');start=time.monotonic();sim=model=None
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
    def event(x):x['elapsed_seconds']=time.monotonic()-start;events.write(json.dumps(x)+'\n');events.flush();print(json.dumps(x),flush=True)
    def check():
        assert time.time()<deadline,'Collection deadline';assert all(sha256_file(ROOT/n)==h for n,h in frozen.items()),'Changed frozen source'
    def start_sim(row,phase):
        check();w=Worker(run,phase,'simulator',row)
        try:obs=w.ready()
        except BaseException:w.close();raise
        path=ART/w.job;ref=run/'references'/f'origin{row["origin"]}'
        initial=admit_start(*state(ref/'initial'),*state(path/'initial'),obs['initial_image_comparison'],p)
        decision=admit_start(*state(ref/'decision'),*state(path/'decision'),obs['image_comparison'],p)
        row.update(status='started',sim_job=w.job,reset_check=initial,decision_check=decision,valid_start=initial['development_admitted'] and decision['development_admitted'])
        if not row['valid_start'] or obs['total_actions']!=96 or obs['success']:w.close();raise ValueError('Replay admission failed')
        return w,obs
    def first(w,row,obs):
        proposal=report['origins'][str(row['origin'])]['plans'][row['plan']]
        return w.ask({'kind':'step','candidate':proposal['candidate'],'candidate_input_digest':proposal['manifest']['input_digest'],'current_input_digest':obs['observation_manifest']['digest'],'steps':32})
    def finish(w,row,full):
        w.close();assert read(ROOT/'outputs/jobs'/w.job/'result.json')['state']=='succeeded'
        ep=read(ART/w.job/'episode.json');ss=lines(ART/w.job/'steps.jsonl');tt=lines(ART/w.job/'task-trace.jsonl')
        prefix=read(run/'prefixes'/f'origin{row["origin"]}.json');assert [s['actual_action'][:7] for s in ss[:96]]==prefix['actions']
        if full:row['trace_audit']=validate_trace(ss,tt,ep['completed'],ep['success'],ep['initial_time'],ep['initial_step'])
        row.update(status='finished',actions=len(ss),success=ep['success'],completed=ep['completed'],nominal32_receipt=ep['nominal32_receipt'])
        report['reference_storage_bytes']+=ep['reference_storage_bytes'];assert report['reference_storage_bytes']<=p['reference_storage_maximum_bytes']
        return ep
    try:
        # Fresh endpoint-only controls compare unmodified commands to archived128 targets.
        for o in ORIGINS:
            row={'origin':o,'plan':'base','repeat':0,'continuation_seed':195};report['controls'].append(row);sim,obs=start_sim(row,f'e{o}-control');obs=first(sim,row,obs)
            ep=finish(sim,row,False);sim=None;assert len(ep['chunks'])==1 and row['actions']==128 and not row['completed']
            source=next(x for x in report['baseline'] if x['origin']==o and x['repeat']==0);oldpath=ART/source['sim_job']/'afterfirst';newpath=ART/row['sim_job']/'afterfirst'
            delta=legal_delta(old/'observations'/source['nominal32_receipt']['observation']/'observation.npz',run/'observations'/row['nominal32_receipt']['observation']/'observation.npz')
            a,b=state(oldpath),state(newpath);check_endpoint=admit_start(*a,*b,delta,p);assert check_endpoint['development_admitted']
            row['endpoint_check']=check_endpoint;event({'event':'baseline_endpoint_control_passed','origin':o})
        for o in ORIGINS:
            for plan in NEW_PLANS:
                phase=f'e{o}-{plan}';check();model=Worker(run,phase,'model');ready=model.ready();report['model_phases'].append({'phase':phase,'job':model.job});event({'event':'model_ready','phase':phase})
                for row in [x for x in report['new_branches'] if x['origin']==o and x['plan']==plan]:
                    sim,obs=start_sim(row,phase);obs=first(sim,row,obs)
                    while not obs['terminal']:
                        check();assert len(report['model_calls'])<1080;name=f'continuation{len(report["model_calls"])+1:05d}'
                        proposal=model.ask({'kind':'generate','observation':obs['observation'],'candidate':name,'seed':row['continuation_seed'],'denoising_steps':5,'purpose':'continuation'})
                        assert proposal['manifest']['input_digest']==obs['observation_manifest']['digest'] and proposal['manifest']['seed']==row['continuation_seed']
                        report['model_calls'].append({**proposal,'phase':phase,'session':sim.job,'observation':obs['observation']})
                        obs=sim.ask({'kind':'step','candidate':proposal['candidate'],'candidate_input_digest':proposal['manifest']['input_digest'],'current_input_digest':obs['observation_manifest']['digest'],'steps':min(16,600-obs['total_actions'])})
                    finish(sim,row,True);sim=None;publish(run/f'{row["sim_job"]}-finished.json',row)
                    event({'event':'branch_finished',**{k:row[k] for k in ('origin','plan','repeat','success','actions')}})
                model.close();assert read(ROOT/'outputs/jobs'/model.job/'result.json')['state']=='succeeded';model=None;event({'event':'model_closed','phase':phase})
        report.update(status='completed',summary=summarize(report['new_branches'],report['baseline']))
    except BaseException as exc:report.update(status='incomplete',error=repr(exc));raise
    finally:
        for w in (sim,model):
            if w:
                try:w.close()
                except Exception as exc:report.setdefault('cleanup_errors',[]).append(repr(exc))
        report['seconds']=time.monotonic()-start;publish(run/'result.json',report);events.close()
if __name__=='__main__':main()
