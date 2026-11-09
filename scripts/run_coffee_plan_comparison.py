"""Execute the authorized36 matched32 branches and12 original-plan feedback controls."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.coffee_plans import CANDIDATES, ORIGINS, STREAMS, require_protocol, slots, summarize, validate_prefix
from wmd.coffee_qualification import require_observation, validate_trace
from wmd.comparison import admit_start
from wmd.comparison_execution import bundle
from wmd.core import digest
from wmd.pilot_exchange import label, publish
from run_dgx_pilot import Worker as PilotWorker

ARTIFACTS = ROOT / 'outputs/dgx_limits_2026-11-04'


def read(path):
    return json.loads(path.read_text())


def state(base):
    with gzip.open(base / 'initial-private-state.json.gz', 'rt') as f:
        private = json.load(f)
    return private, read(base / 'initial-physics.json')


class Worker(PilotWorker):
    def __init__(self, run, run_id, phase, role, row=None):
        self.role = role
        session = f'e{row["origin"]}-{row["arm"]}-c{row["candidate_seed"]}-r{row["repeat"]}' if row else None
        self.job = label(f'gp-{run_id}-{phase}-model' if role == 'model' else f'gp-{run_id}-{session}-sim')
        self.control = run / phase / ('model-control' if role == 'model' else f'sim-control/{session}')
        self.replies = run / phase / ('model-replies' if role == 'model' else f'sim-replies/{session}')
        self.control.mkdir(parents=True, exist_ok=False); self.replies.mkdir(parents=True, exist_ok=False)
        self.index = 0
        command = [sys.executable, '-B', 'scripts/dgx_run.py', '--job-id', self.job,
                   '--image', 'torch' if role == 'model' else 'sim', '--gpu', '2' if role == 'model' else '1',
                   '--cpu-offset', '2' if role == 'model' else '0', '--timeout', '1500' if role == 'model' else '700',
                   '--grasp-root', str(run), '--grasp-role', role, '--grasp-phase', phase]
        if role == 'model':
            command += ['--models', '--reference', 'bfloat16']
        else:
            command += ['--kitchen', '--readonly-xml', '--context-cleanup', '--grasp-session', session]
        command += ['diagnostics/coffee_plan_comparison_2026-11-09/worker.py', role]
        if role == 'simulator':
            command += ['--seed', str(row['origin']), '--session', session, '--arm', row['arm'],
                        '--candidate-seed', str(row['candidate_seed']), '--stream', str(row['continuation_seed'])]
        self.stdout = (run / (self.job+'.stdout.log')).open('x'); self.stderr = (run / (self.job+'.stderr.log')).open('x')
        self.proc = subprocess.Popen(command, cwd=ROOT, stdout=self.stdout, stderr=self.stderr)


def prepare(run, p):
    source = ROOT / 'outputs/coffee_qualification_2026-11-09' / p['source_run']
    if sha256_file(source / 'result.json') != p['source_result_sha256']:
        raise ValueError('Completed qualification result changed')
    source_files = read(ROOT / 'configs/coffee-plan-source-files-2026-11-09.json')
    if any(sha256_file(ROOT / f) != h for f, h in source_files.items()):
        raise ValueError('Trusted transferred qualification artifacts changed')
    original = read(source / 'result.json')
    if original['status'] != 'completed' or len(original['episodes']) != 8:
        raise ValueError('Source is not the completed eight-episode qualification')
    origins = {}
    for o in ORIGINS:
        row = next(r for r in original['episodes'] if r['environment_seed'] == o)
        base = ARTIFACTS / row['sim_job']; episode = read(base / 'episode.json')
        steps = [json.loads(s) for s in (base / 'steps.jsonl').read_text().splitlines()]
        actions = [s['actual_action'][:7] for s in steps[:96]]
        if len(steps) < 128 or any(s['success'] for s in steps[:96]):
            raise ValueError('Source prefix unavailable or successful before decision')
        initial_name, anchor_name = f'e{o}-obs0000', f'e{o}-obs0096'
        for name, count in [(initial_name, 0), (anchor_name, 96)]:
            manifest = bundle(source / 'observations' / name, 'wmd.observation.v1')
            require_observation(manifest, o, 1, 1, count)
            shutil.copytree(source / 'observations' / name, run / 'observations' / name)
        anchor = bundle(run / 'observations' / anchor_name, 'wmd.observation.v1')
        prefix = {'origin': o, 'decision_action_index': 96, 'actions': actions, 'actions_sha256': digest(actions),
                  'initial_observation': initial_name, 'decision_observation': anchor_name,
                  'decision_input_digest': anchor['digest'], 'source_chunks': []}
        for i, chunk in enumerate(episode['chunks'][:6]):
            if chunk['total_actions'] != (i+1)*16 or chunk['steps_executed'] != 16:
                raise ValueError('Original prefix chunk contract differs')
            name = f'e{o}-prefix{i+1:02d}'
            shutil.copytree(source / 'candidates' / chunk['candidate'], run / 'prefix_candidates' / name)
            prefix['source_chunks'].append(name)
        validate_prefix(prefix, o); publish(run / 'prefixes' / f'origin{o}.json', prefix)
        source_proposal = next(c for c in episode['chunks'] if c['total_actions'] == 112)
        m = bundle(source / 'candidates' / source_proposal['candidate'], 'wmd.candidate.v1')
        if m['input_digest'] != anchor['digest'] or m['seed'] != 195 or m['digest'] != source_proposal['candidate_digest']:
            raise ValueError('Cached proposal is not original96-conditioned seed195')
        name = f'e{o}-plan195'
        shutil.copytree(source / 'candidates' / source_proposal['candidate'], run / 'candidates' / name)
        for count, boundary in [(0, 'initial'), (96, 'decision')]:
            ref = next(r for r in episode['references'] if r['episode_action_index'] == count)
            dest = run / 'references' / f'origin{o}' / boundary; dest.mkdir(parents=True)
            for f in ref['files']:
                path = base / f['file']
                if sha256_file(path) != f['sha256'] or path.stat().st_size != f['bytes']:
                    raise ValueError('Original reference-state file changed')
                shutil.copyfile(path, dest / path.name)
            from wmd.pilot_rules import without_images
            publish(dest / 'initial-nonimage-state.json', without_images(state(dest)[0]))
        origins[str(o)] = {'source_job': row['sim_job'], 'initial_observation': initial_name,
                           'anchor_observation': anchor_name, 'anchor_manifest': anchor,
                           'proposals': {'195': {'status': 'cached', 'candidate': name, 'manifest': m}}}
    publish(run / 'sources.json', origins)
    return origins


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Grasp comparison interrupted by signal{signum}')
    signal.signal(signal.SIGTERM, interrupted)
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--run-id', default='grasp-01')
    a = parser.parse_args(); run_id = label(a.run_id)
    if ROOT != Path('/raid/users_data/nsassy/World-Model-Decisions') or os.getuid() != 1005 or len(run_id) > 16:
        raise RuntimeError('Declared DGX RAID account and short run ID required')
    if subprocess.check_output(['git','status','--porcelain'], cwd=ROOT, text=True).strip():
        raise RuntimeError('Refuse dirty source')
    protocol_file = ROOT / 'configs/coffee-plan-comparison-2026-11-09.json'
    p = read(protocol_file); require_protocol(p)
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])
    run = ROOT / 'outputs/coffee_plan_comparison_2026-11-09' / run_id; run.mkdir(parents=True, exist_ok=False)
    for folder in ['observations','candidates','prefixes','references','prefix_candidates']:
        (run / folder).mkdir()
    origins = prepare(run, p)
    code = subprocess.check_output(['git','ls-files','src','scripts','configs'], cwd=ROOT, text=True).splitlines()
    code += ['diagnostics/coffee_plan_comparison_2026-11-09/worker.py','diagnostics/comparison_bank_2026-11-05/worker.py']
    frozen = {f: sha256_file(ROOT / f) for f in code}
    frozen.update(read(ROOT / 'configs/coffee-plan-source-files-2026-11-09.json'))
    frozen.update({str(f.relative_to(ROOT)): sha256_file(f) for folder in ['observations','candidates','prefixes','references','prefix_candidates']
                   for f in (run / folder).rglob('*') if f.is_file()})
    deadline = time.time()+25200
    publish(run / 'run.json', {'protocol': p, 'protocol_sha256': sha256_file(protocol_file),
                              'source_commit': subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                              'frozen_files': frozen, 'absolute_execution_deadline_epoch': deadline})
    report = {'status':'running','branches':slots(),'origins':origins,'model_calls':[],'model_phases':[]}
    start = time.monotonic(); events = (run / 'events.jsonl').open('x'); model = sim = None

    def event(row):
        row['elapsed_seconds'] = time.monotonic()-start
        events.write(json.dumps(row,allow_nan=False)+'\n'); events.flush(); print(json.dumps(row,allow_nan=False),flush=True)

    def frozen_check():
        if time.time() > deadline or any(sha256_file(ROOT/f) != h for f,h in frozen.items()):
            raise RuntimeError('Execution deadline or frozen-source check failed')

    def generate(obs, name, stream, phase, session=None):
        if len(report['model_calls']) >= 1460:
            raise RuntimeError('Total query cap reached')
        proposal = model.ask({'kind':'generate','observation':obs['observation'],'candidate':name,'seed':stream})
        if proposal['manifest']['input_digest'] != obs['observation_manifest']['digest'] or proposal['manifest']['seed'] != stream:
            raise ValueError('Generated candidate input/seed differs')
        report['model_calls'].append({'phase':phase,'session':session,'observation':obs['observation'],**proposal})
        return proposal

    try:
        for o in ORIGINS:
            origin = origins[str(o)]
            for group in ['f0','f1','f2','controls']:
                frozen_check(); phase = f'e{o}-{group}'
                model = Worker(run,run_id,phase,'model'); ready = model.ready()
                report['model_phases'].append({'phase':phase,'job':model.job})
                event({'event':'model_ready','phase':phase,'load_seconds':ready['load_seconds']})
                if group == 'f0':
                    for c in [196,197]:
                        origin['proposals'][str(c)] = generate({'observation':origin['anchor_observation'],
                             'observation_manifest':origin['anchor_manifest']},f'e{o}-plan{c}',c,phase)
                    publish(run / f'origin{o}-proposals.json',origin['proposals'])
                    event({'event':'proposals_frozen','origin':o,'candidates':3})
                if group == 'controls':
                    panel = [r for r in report['branches'] if r['origin']==o and r['arm']=='feedback16']
                else:
                    repeat = int(group[-1]); panel = [r for r in report['branches'] if r['origin']==o and r['arm']=='full32' and r['repeat']==repeat]
                    panel = panel[repeat:]+panel[:repeat]
                for row in panel:
                    frozen_check(); session=f'e{o}-{row["arm"]}-c{row["candidate_seed"]}-r{row["repeat"]}'
                    sim = Worker(run,run_id,phase,'simulator',row); row.update(status='started',sim_job=sim.job,phase=phase,session=session)
                    obs = sim.ready(); base=ARTIFACTS/sim.job
                    publish(run/f'{session}-ready.json',obs)
                    initial = admit_start(*state(run/'references'/f'origin{o}'/'initial'),*state(base/'initial'),obs['initial_image_comparison'],p)
                    decision={'development_admitted':False,'reason':'decision state unavailable'}
                    if obs['total_actions']==96 and not obs['success']:
                        require_observation(obs['observation_manifest'],o,1,1,96)
                        decision=admit_start(*state(run/'references'/f'origin{o}'/'decision'),*state(base/'decision'),obs['image_comparison'],p)
                    row.update(reset_check=initial,decision_check=decision,valid_start=initial['development_admitted'] and decision['development_admitted'])
                    publish(run/f'{session}-admission.json',row)
                    if row['valid_start']:
                        proposal=origin['proposals'][str(row['candidate_seed'])]
                        obs=sim.ask({'kind':'step','candidate':proposal['candidate'],
                             'candidate_input_digest':proposal['manifest']['input_digest'],
                             'current_input_digest':obs['observation_manifest']['digest'],
                             'steps':32 if row['arm']=='full32' else 16})
                        while not obs['terminal']:
                            frozen_check()
                            proposal=generate(obs,f'continuation{len(report["model_calls"])+1:05d}',row['continuation_seed'],phase,session)
                            obs=sim.ask({'kind':'step','candidate':proposal['candidate'],
                                 'candidate_input_digest':proposal['manifest']['input_digest'],
                                 'current_input_digest':obs['observation_manifest']['digest'],
                                 'steps':min(16,600-obs['total_actions'])})
                    sim.close(); episode=read(base/'episode.json')
                    steps=[json.loads(s) for s in (base/'steps.jsonl').read_text().splitlines()]
                    task=[json.loads(s) for s in (base/'task-trace.jsonl').read_text().splitlines()]
                    if read(ROOT/'outputs/jobs'/sim.job/'result.json')['state']!='succeeded':
                        raise ValueError('Simulator terminal failure')
                    trace=None
                    if row['valid_start']:
                        trace=validate_trace(steps,task,episode['completed'],episode['success'],episode['initial_time'],episode['initial_step'])
                    prefix=validate_prefix(read(run/'prefixes'/f'origin{o}.json'),o)
                    if [s['actual_action'][:7] for s in steps[:96]]!=prefix[:min(96,len(steps))]:
                        raise ValueError('Actual prefix changed')
                    row.update(status='finished',completed=episode['completed'] if row['valid_start'] else False,
                         success=episode['success'] if row['valid_start'] else None,actions=len(steps),trace_audit=trace,
                         nominal32_receipt=episode['nominal32_receipt'] if row['valid_start'] else None)
                    publish(run/f'{session}.json',row); sim=None
                    event({'event':'branch_finished',**{k:row[k] for k in ['origin','arm','candidate_seed','continuation_seed','valid_start','success','actions']}})
                queries=sum(c['phase']==phase for c in report['model_calls'])
                if queries>100:
                    raise ValueError('Phase query cap exceeded')
                model.close()
                if read(ROOT/'outputs/jobs'/model.job/'result.json')['state']!='succeeded':
                    raise ValueError('Model terminal failure')
                model=None; event({'event':'phase_finished','phase':phase,'queries':queries})
            publish(run/f'origin{o}-completed.json',{'finished':12})
        if len(report['branches'])!=48 or any(r['status']!='finished' for r in report['branches']):
            raise ValueError('Incomplete48-slot inventory')
        report.update(status='completed',summary=summarize(report['branches'],origins))
    except (Exception,KeyboardInterrupt) as exc:
        report.update(status='incomplete',error=repr(exc)); raise
    finally:
        for worker in [sim,model]:
            if worker:
                try: worker.close()
                except Exception as exc: report.setdefault('cleanup_errors',[]).append(repr(exc))
        report['seconds']=time.monotonic()-start; publish(run/'result.json',report); events.close()


if __name__=='__main__':
    main()
