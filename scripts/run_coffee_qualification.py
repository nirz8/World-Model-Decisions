"""Run only the eight frozen native-distribution CoffeeSetupMug episodes."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.coffee_qualification import require_protocol, require_observation, request_steps, summarize, validate_trace
from wmd.pilot_exchange import label, publish
from run_dgx_pilot import Worker as PilotWorker

ARTIFACTS = ROOT / 'outputs/dgx_limits_2026-11-04'


def read(path):
    return json.loads(path.read_text())


class Worker(PilotWorker):
    def __init__(self, run, run_id, phase, role, case):
        self.role = role
        self.job = label(f'cq-{run_id}-{phase}-' + ('model' if role == 'model' else 'sim'))
        self.control = run / phase / ('model-control' if role == 'model' else f'sim-control/{phase}')
        self.replies = run / phase / ('model-replies' if role == 'model' else f'sim-replies/{phase}')
        self.control.mkdir(parents=True, exist_ok=False)
        self.replies.mkdir(parents=True, exist_ok=False)
        self.index = 0
        command = [sys.executable, '-B', 'scripts/dgx_run.py', '--job-id', self.job,
                   '--image', 'torch' if role == 'model' else 'sim', '--gpu', '2' if role == 'model' else '1',
                   '--cpu-offset', '2' if role == 'model' else '0', '--timeout', '1500' if role == 'model' else '700',
                   '--coffee-root', str(run), '--coffee-role', role, '--coffee-phase', phase]
        if role == 'model':
            command += ['--models', '--reference', 'bfloat16']
        else:
            command += ['--kitchen', '--readonly-xml', '--context-cleanup', '--coffee-session', phase]
        command += ['diagnostics/coffee_qualification_2026-11-09/worker.py', role]
        if role == 'simulator':
            command += ['--seed', str(case['environment_seed']), '--session', phase,
                        '--layout', str(case['layout']), '--style', str(case['style'])]
        self.stdout = (run / (self.job + '.stdout.log')).open('x')
        self.stderr = (run / (self.job + '.stderr.log')).open('x')
        self.proc = subprocess.Popen(command, cwd=ROOT, stdout=self.stdout, stderr=self.stderr)


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Qualification interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-id', default='coffee-01')
    a = p.parse_args()
    if ROOT != Path('/raid/users_data/nsassy/World-Model-Decisions') or os.getuid() != 1005:
        raise RuntimeError('Declared DGX RAID account required')
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip():
        raise RuntimeError('Refuse dirty source')
    protocol_file = ROOT / 'configs/coffee-qualification-2026-11-09.json'
    protocol = read(protocol_file)
    require_protocol(protocol)
    run_id = label(a.run_id)
    if len(run_id) > 16:
        raise ValueError('Run ID too long')
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])
    run = ROOT / 'outputs/coffee_qualification_2026-11-09' / run_id
    run.mkdir(parents=True, exist_ok=False)
    for folder in ['observations', 'candidates']:
        (run / folder).mkdir()
    code = subprocess.check_output(['git', 'ls-files', 'src', 'scripts', 'configs'], cwd=ROOT, text=True).splitlines()
    code += ['diagnostics/coffee_qualification_2026-11-09/worker.py', 'diagnostics/comparison_bank_2026-11-05/worker.py']
    frozen = {f: sha256_file(ROOT / f) for f in code}
    deadline = time.time() + 7200
    publish(run / 'run.json', {'protocol': protocol, 'protocol_sha256': sha256_file(protocol_file),
                              'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                              'frozen_files': frozen, 'absolute_execution_deadline_epoch': deadline})
    report = {'status': 'running', 'episodes': [{**c, 'success': None, 'completed': False, 'status': 'not_started'}
                                               for c in protocol['cases']], 'model_calls': []}
    start = time.monotonic()
    events = (run / 'events.jsonl').open('x')
    model = sim = None

    def event(row):
        row['elapsed_seconds'] = time.monotonic() - start
        events.write(json.dumps(row, allow_nan=False) + '\n'); events.flush()
        print(json.dumps(row, allow_nan=False), flush=True)

    def frozen_check():
        if time.time() > deadline or any(sha256_file(ROOT / f) != h for f, h in frozen.items()):
            raise RuntimeError('Deadline or frozen-source check failed')

    try:
        for row in report['episodes']:
            frozen_check()
            seed, layout, style = [row[k] for k in ['environment_seed', 'layout', 'style']]
            phase = f'e{seed}'
            sim = Worker(run, run_id, phase, 'simulator', row)
            row.update(status='started', sim_job=sim.job)
            obs = sim.ready()
            require_observation(obs['observation_manifest'], seed, layout, style, 0)
            event({'event': 'task_ready', 'environment_seed': seed, 'layout': layout, 'style': style,
                   'instruction': obs['observation_manifest']['instruction']})
            frozen_check()
            model = Worker(run, run_id, phase, 'model', row)
            row['model_job'] = model.job
            ready = model.ready()
            event({'event': 'model_ready', 'environment_seed': seed, 'load_seconds': ready['load_seconds']})
            queries = 0
            while not obs['terminal']:
                frozen_check()
                if queries >= 38 or len(report['model_calls']) >= 304:
                    raise RuntimeError('Frozen query cap reached')
                queries += 1
                candidate = f'e{seed}-query{queries:02d}'
                proposal = model.ask({'kind': 'generate', 'observation': obs['observation'], 'candidate': candidate, 'seed': 195})
                if proposal['manifest']['input_digest'] != obs['observation_manifest']['digest'] or proposal['manifest']['seed'] != 195:
                    raise ValueError('Model receipt/current input mismatch')
                report['model_calls'].append({'phase': phase, 'observation': obs['observation'], **proposal})
                obs = sim.ask({'kind': 'step', 'candidate': candidate,
                               'current_input_digest': obs['observation_manifest']['digest'],
                               'steps': request_steps(obs['total_actions'])})
                require_observation(obs['observation_manifest'], seed, layout, style, obs['total_actions'])
                event({'event': 'chunk', 'environment_seed': seed, 'actions': obs['total_actions'], 'success': obs['success'], 'queries': queries})
            sim.close()
            base = ARTIFACTS / sim.job
            episode = read(base / 'episode.json')
            steps = [json.loads(s) for s in (base / 'steps.jsonl').read_text().splitlines()]
            task = [json.loads(s) for s in (base / 'task-trace.jsonl').read_text().splitlines()]
            trace = validate_trace(steps, task, episode['completed'], episode['success'], episode['initial_time'], episode['initial_step'])
            if read(ROOT / 'outputs/jobs' / sim.job / 'result.json')['state'] != 'succeeded':
                raise ValueError('Simulator did not stop cleanly')
            sim = None
            model.close()
            if read(ROOT / 'outputs/jobs' / model.job / 'result.json')['state'] != 'succeeded':
                raise ValueError('Model did not stop cleanly')
            model = None
            row.update(status='finished', completed=True, success=episode['success'], actions=len(steps),
                       model_queries=queries, trace_audit=trace, reference_storage_bytes=episode['reference_storage_bytes'])
            publish(run / f'{phase}-completed.json', row)
            event({'event': 'episode_finished', **row})
        report.update(status='completed', summary=summarize(report['episodes']))
    except (Exception, KeyboardInterrupt) as exc:
        report.update(status='incomplete', error=repr(exc))
        raise
    finally:
        for worker in [sim, model]:
            if worker:
                try:
                    worker.close()
                except Exception as exc:
                    report.setdefault('cleanup_errors', []).append(repr(exc))
        report['seconds'] = time.monotonic() - start
        publish(run / 'result.json', report)
        events.close()


if __name__ == '__main__':
    main()
