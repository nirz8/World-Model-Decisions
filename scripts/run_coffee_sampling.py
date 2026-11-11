"""Execute one frozen5-vs20 joint-plan contrast, using measured task outcomes."""
import gzip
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
from wmd.coffee_sampling import ORIGINS,STREAMS,legal_delta,require_protocol,slots,summarize
from wmd.coffee_qualification import require_observation,validate_trace
from wmd.comparison import admit_start,choose
from wmd.comparison_execution import bundle
from wmd.pilot_exchange import label,publish
from run_dgx_pilot import Worker as PilotWorker
from run_coffee_plan_comparison import prepare as prepare_original,state

ARTIFACTS=ROOT/'outputs/dgx_limits_2026-11-04'
def read(path):return json.loads(Path(path).read_text())
def lines(path):return [json.loads(s) for s in Path(path).read_text().splitlines()]

class Worker(PilotWorker):
    def __init__(self,run,run_id,phase,role,row=None):
        self.role=role
        session=(f'e{row["origin"]}-check5' if row.get('technical_only') else f'e{row["origin"]}-p20-r{row["repeat"]}') if row else None
        self.job=label(f'cs-{run_id}-{phase}-model' if role=='model' else f'cs-{run_id}-{session}-sim')
        self.control=run/phase/('model-control' if role=='model' else f'sim-control/{session}')
        self.replies=run/phase/('model-replies' if role=='model' else f'sim-replies/{session}')
        self.control.mkdir(parents=True);self.replies.mkdir(parents=True);self.index=0
        timeout=600 if phase=='proposals' else 1800
        cmd=[sys.executable,'-B','scripts/dgx_run.py','--job-id',self.job,'--image','torch' if role=='model' else 'sim',
             '--gpu','2' if role=='model' else '1','--cpu-offset','2' if role=='model' else '0',
             '--timeout',str(timeout if role=='model' else 700),'--sampling-root',str(run),'--sampling-role',role,'--sampling-phase',phase]
        if role=='model':cmd+=['--models','--reference','bfloat16','diagnostics/coffee_sampling_2026-11-11/model_worker.py']
        else:
            cmd+=['--kitchen','--readonly-xml','--context-cleanup','--sampling-session',session,
                  'diagnostics/coffee_plan_comparison_2026-11-09/worker.py','simulator',
                  '--seed',str(row['origin']),'--session',session,'--arm','full32',
                  '--candidate-seed','195','--stream',str(row['continuation_seed'])]
        self.stdout=(run/(self.job+'.stdout.log')).open('x');self.stderr=(run/(self.job+'.stderr.log')).open('x')
        self.proc=subprocess.Popen(cmd,cwd=ROOT,stdout=self.stdout,stderr=self.stderr)

def prepare(run,p):
    source=ROOT/'outputs/coffee_plan_comparison_2026-11-09'/p['source_run']
    assert sha256_file(source/'result.json')==p['source_result_sha256']
    old=read(source/'result.json');assert old['status']=='completed'
    origins=prepare_original(run,read(ROOT/'configs/coffee-plan-comparison-2026-11-09.json'))
    baseline=[r for r in old['branches'] if r['arm']=='full32' and r['candidate_seed']==195]
    assert len(baseline)==12 and all(r['valid_start'] and r['completed'] and type(r['success']) is bool for r in baseline)
    for o in ORIGINS:
        origin=origins[str(o)];origin['plans']={'5':origin['proposals']['195']}
        row=next(r for r in baseline if r['origin']==o and r['repeat']==0)
        old_base=ARTIFACTS/row['sim_job'];episode=read(old_base/'episode.json');ref=episode['references']['afterfirst']
        dest=run/'references'/f'origin{o}'/'afterfirst';dest.mkdir()
        for name,f in ref['files'].items():
            path=old_base/'afterfirst'/name;assert sha256_file(path)==f['sha256']
            shutil.copyfile(path,dest/name)
        observation=episode['nominal32_receipt']['observation'];name=f'e{o}-baseline128'
        shutil.copytree(source/'observations'/observation,run/'observations'/name)
        origin.update(baseline128_observation=name,baseline_reference_job=row['sim_job'])
    publish(run/'cached-baseline.json',{'source_result_sha256':p['source_result_sha256'],'branches':baseline})
    return origins,baseline

def main():
    def interrupted(signum,_frame):raise KeyboardInterrupt(f'Sampling comparison interrupted by{signum}')
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
    assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
    assert not subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip()
    cfg=ROOT/'configs/coffee-sampling-2026-11-11.json';p=read(cfg);require_protocol(p)
    run_id='sampling-01';run=ROOT/'outputs/coffee_sampling_2026-11-11'/run_id;run.mkdir(parents=True)
    for folder in ('observations','candidates','prefixes','references','prefix_candidates'):(run/folder).mkdir()
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
    origins,baseline=prepare(run,p)
    code=subprocess.check_output(['git','ls-files','src','scripts','configs'],cwd=ROOT,text=True).splitlines()
    code+=['diagnostics/coffee_sampling_2026-11-11/model_worker.py','diagnostics/coffee_plan_comparison_2026-11-09/worker.py',
           'docs/COFFEE_SAMPLING_COMPARISON_2026-11-11.md']
    frozen={name:sha256_file(ROOT/name) for name in code}
    frozen.update({str(f.relative_to(ROOT)):sha256_file(f) for folder in ('prefixes','references','prefix_candidates')
                   for f in (run/folder).rglob('*') if f.is_file()})
    deadline=time.time()+p['coordinator_timeout_seconds']
    publish(run/'run.json',{'protocol':p,'protocol_sha256':sha256_file(cfg),'source_commit':subprocess.check_output(
        ['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'frozen_files':frozen,'absolute_execution_deadline_epoch':deadline})
    report={'status':'running','branches':slots(),'technical_controls':[],'origins':origins,'model_calls':[],
            'model_phases':[],'reference_storage_bytes':0}
    start=time.monotonic();events=(run/'events.jsonl').open('x');model=sim=None
    def event(row):
        row['elapsed_seconds']=time.monotonic()-start;events.write(json.dumps(row,allow_nan=False)+'\n');events.flush()
        print(json.dumps(row,allow_nan=False),flush=True)
    def frozen_check():
        if time.time()>deadline or any(sha256_file(ROOT/n)!=h for n,h in frozen.items()):raise RuntimeError('Deadline/source identity failed')
    def generate(obs,name,seed,steps,purpose,phase,session=None):
        frozen_check()
        if len(report['model_calls'])>=p['model_queries_total_maximum']:raise RuntimeError('Query cap reached')
        answer=model.ask({'kind':'generate','observation':obs['observation'],'candidate':name,'seed':seed,
                          'denoising_steps':steps,'purpose':purpose})
        m=answer['manifest']
        assert m['seed']==seed and m['input_digest']==obs['observation_manifest']['digest']
        assert m['runtime_profile'].get('joint_denoising_steps',5)==steps
        report['model_calls'].append(dict(answer,observation=obs['observation'],phase=phase,session=session))
        return answer
    def start_model(phase):
        worker=Worker(run,run_id,phase,'model')
        try:ready=worker.ready()
        except (Exception,KeyboardInterrupt):
            worker.close();raise
        report['model_phases'].append({'phase':phase,'job':worker.job})
        event({'event':'model_ready','phase':phase,'load_seconds':ready['load_seconds']});return worker
    def close_model(worker,phase):
        worker.close();assert read(ROOT/'outputs/jobs'/worker.job/'result.json')['state']=='succeeded'
        calls=sum(c['phase']==phase for c in report['model_calls']);assert calls<=100
        event({'event':'phase_finished','phase':phase,'queries':calls})
    def admission(worker,row,obs):
        o=row['origin'];base=ARTIFACTS/worker.job
        initial=admit_start(*state(run/'references'/f'origin{o}'/'initial'),*state(base/'initial'),obs['initial_image_comparison'],p)
        decision={'development_admitted':False}
        if obs['total_actions']==96 and not obs['success']:
            require_observation(obs['observation_manifest'],o,1,1,96)
            decision=admit_start(*state(run/'references'/f'origin{o}'/'decision'),*state(base/'decision'),obs['image_comparison'],p)
        row.update(reset_check=initial,decision_check=decision,valid_start=initial['development_admitted'] and decision['development_admitted'])
        publish(run/(worker.job+'-ready.json'),obs)
        if not row['valid_start']:raise RuntimeError('Baseline replay admission failed; slot remains unknown')
    def finish_sim(worker,row,technical=False):
        worker.close();base=ARTIFACTS/worker.job;episode=read(base/'episode.json')
        assert read(ROOT/'outputs/jobs'/worker.job/'result.json')['state']=='succeeded'
        steps=lines(base/'steps.jsonl');task=lines(base/'task-trace.jsonl')
        prefix=read(run/'prefixes'/f'origin{row["origin"]}.json')['actions']
        assert [s['actual_action'][:7] for s in steps[:96]]==prefix
        row.update(sim_job=worker.job,actions=len(steps),status='finished',nominal32_receipt=episode['nominal32_receipt'])
        if technical:
            assert len(steps)==128 and episode['success'] is None and not episode['completed']
            row.update(completed_task_outcome=None,excluded_from_primary=True)
        else:
            audit=validate_trace(steps,task,episode['completed'],episode['success'],episode['initial_time'],episode['initial_step'])
            row.update(completed=episode['completed'],success=episode['success'],trace_audit=audit)
        report['reference_storage_bytes']+=episode['reference_storage_bytes']
        assert report['reference_storage_bytes']<=p['reference_storage_maximum_bytes']
        publish(run/(worker.job+'-finished.json'),row)
    try:
        # Freeze every alternative and every deployable selection before new outcomes.
        model=start_model('proposals')
        for o in ORIGINS:
            origin=origins[str(o)];obs={'observation':origin['anchor_observation'],'observation_manifest':origin['anchor_manifest']}
            check=generate(obs,f'e{o}-verify5',195,5,'compatibility','proposals')
            assert check['manifest']==origin['plans']['5']['manifest'],'Default5 candidate changed; preserve failure and stop'
            origin['default_regeneration_exact']=True
            origin['plans']['20']=generate(obs,f'e{o}-plan20',195,20,'alternative','proposals')
        values={str(o):{n:origins[str(o)]['plans'][n]['manifest']['value'] for n in ('5','20')} for o in ORIGINS}
        choices={o:choose({int(k):v for k,v in value.items()},[5,20]) for o,value in values.items()}
        publish(run/'frozen-plans-and-selectors.json',{'origins':origins,'values':values,'native_selected':choices,'tie_rule':'first5'})
        close_model(model,'proposals');model=None;event({'event':'all_plans_frozen','alternatives':4,'exact_default_checks':4})
        for o in ORIGINS:
            phase=f'e{o}';frozen_check();origin=origins[str(o)]
            # First transport only: fresh baseline128 replay; no continuation outcomes.
            control={'origin':o,'technical_only':True,'candidate_seed':195,'continuation_seed':195,'success':None,'valid_start':False}
            report['technical_controls'].append(control);sim=Worker(run,run_id,phase,'simulator',control);control['sim_job']=sim.job
            obs=sim.ready();admission(sim,control,obs);proposal=origin['plans']['5']
            end=sim.ask({'kind':'step','candidate':proposal['candidate'],'candidate_input_digest':proposal['manifest']['input_digest'],
                         'current_input_digest':obs['observation_manifest']['digest'],'steps':32})
            bundle(run/'observations'/origin['baseline128_observation'],'wmd.observation.v1')
            bundle(run/'observations'/end['observation'],'wmd.observation.v1')
            image_check=legal_delta(run/'observations'/origin['baseline128_observation']/'observation.npz',
                                    run/'observations'/end['observation']/'observation.npz')
            endpoint=admit_start(*state(run/'references'/f'origin{o}'/'afterfirst'),*state(ARTIFACTS/sim.job/'afterfirst'),image_check,p)
            control['endpoint_check']=endpoint;assert endpoint['development_admitted'],'Baseline128 physics/state changed'
            finish_sim(sim,control,True);sim=None;event({'event':'baseline_endpoint_check','origin':o,
                'strict_legal_equality':endpoint['strict_legal_equality'],'changed_channels':image_check['changed_channels']})
            model=start_model(phase)
            for row in [r for r in report['branches'] if r['origin']==o]:
                frozen_check();session=f'e{o}-p20-r{row["repeat"]}';row.update(status='started',phase=phase,session=session)
                sim=Worker(run,run_id,phase,'simulator',row);row['sim_job']=sim.job;obs=sim.ready();admission(sim,row,obs)
                proposal=origin['plans']['20']
                obs=sim.ask({'kind':'step','candidate':proposal['candidate'],'candidate_input_digest':proposal['manifest']['input_digest'],
                             'current_input_digest':obs['observation_manifest']['digest'],'steps':32})
                while not obs['terminal']:
                    proposal=generate(obs,f'continuation{len(report["model_calls"])+1:05d}',row['continuation_seed'],5,'continuation',phase,session)
                    obs=sim.ask({'kind':'step','candidate':proposal['candidate'],'candidate_input_digest':proposal['manifest']['input_digest'],
                                 'current_input_digest':obs['observation_manifest']['digest'],'steps':min(16,600-obs['total_actions'])})
                finish_sim(sim,row);sim=None
                event({'event':'branch_finished',**{k:row[k] for k in ('origin','continuation_seed','success','actions')}})
            close_model(model,phase);model=None
        assert all(r['status']=='finished' for r in report['branches']) and len(report['technical_controls'])==4
        report.update(status='completed',summary=summarize(report['branches'],baseline,values))
    except (Exception,KeyboardInterrupt) as exc:
        report.update(status='incomplete',error=repr(exc));raise
    finally:
        for worker in (sim,model):
            if worker:
                try:worker.close()
                except Exception as exc:report.setdefault('cleanup_errors',[]).append(repr(exc))
        report['seconds']=time.monotonic()-start;publish(run/'result.json',report);events.close()

if __name__=='__main__':main()
