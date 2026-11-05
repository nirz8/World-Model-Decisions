"""One bounded two-origin block of the frozen DGX comparison bank."""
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
from wmd.pilot_exchange import label, publish
from wmd.pilot_rules import require_observation_origin
from wmd.comparison import admit_start, summarize_origin
from run_dgx_pilot import Worker as PilotWorker

ARTIFACTS = ROOT / 'outputs/dgx_limits_2026-11-04'


class Worker(PilotWorker):
    def __init__(self, run, run_id, phase, role, session=None, seed=None, reference=None):
        self.role, self.session = role, session
        self.job = label(f'cb-{run_id}-{phase}-model' if role == 'model' else f'cb-{run_id}-{session}-sim')
        base = run / phase
        self.control = base / 'model-control' if role == 'model' else base / 'sim-control' / session
        self.replies = base / 'model-replies' if role == 'model' else base / 'sim-replies' / session
        self.control.mkdir(parents=True, exist_ok=False)
        self.replies.mkdir(parents=True, exist_ok=False)
        self.index = 0
        command = [sys.executable, '-B', 'scripts/dgx_run.py', '--job-id', self.job,
                   '--image', 'torch' if role == 'model' else 'sim', '--gpu', '2' if role == 'model' else '1',
                   '--cpu-offset', '2' if role == 'model' else '0', '--timeout', '1500' if role == 'model' else '700',
                   '--comparison-root', str(run), '--comparison-role', role, '--comparison-phase', phase]
        if role == 'model':
            command += ['--models', '--reference', 'bfloat16']
        else:
            command += ['--kitchen', '--readonly-xml', '--context-cleanup', '--comparison-session', session]
        command += ['diagnostics/comparison_bank_2026-11-05/worker.py', role]
        if role == 'simulator':
            command += ['--seed', str(seed), '--session', session]
            if reference:
                command += ['--reference-observation', reference]
        self.stdout = (run / (self.job + '.stdout.log')).open('x')
        self.stderr = (run / (self.job + '.stderr.log')).open('x')
        self.proc = subprocess.Popen(command, cwd=ROOT, stdout=self.stdout, stderr=self.stderr)


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Comparison interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--block', type=int, choices=range(4), required=True)
    p.add_argument('--run-id', required=True)
    args = p.parse_args()
    if ROOT != Path('/raid/users_data/nsassy/World-Model-Decisions') or os.getuid() != 1005:
        raise RuntimeError('This bounded runner is declared for the DGX RAID account')
    run_id = label(args.run_id)
    if len(run_id) > 16:
        raise ValueError('Run ID too long for bounded job identifiers')
    protocol_file = ROOT / 'configs/comparison-bank-2026-11-05.json'
    protocol = json.loads(protocol_file.read_text())
    origins = protocol['environment_seeds'][2 * args.block:2 * args.block + 2]
    candidates = protocol['candidate_seeds']
    streams = protocol['continuation_seeds']
    if candidates != [195, 196, 197] or streams != [195, 196, 197] or len(origins) != 2:
        raise ValueError('Frozen protocol changed; audit the runner before using it')
    run = ROOT / 'outputs/comparison_bank_2026-11-05' / run_id
    run.mkdir(parents=True, exist_ok=False)
    for name in ['observations', 'candidates']:
        (run / name).mkdir()
    publish(run / 'run.json', {'protocol': protocol, 'protocol_sha256': sha256_file(protocol_file),
                               'block': args.block, 'origins': origins,
                               'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                               'source_status': subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip(),
                               'native_equivalence_assumed_for_exploration_not_measured': True})
    report = {'status': 'running', 'block': args.block, 'origins': {}, 'branches': [], 'model_calls': [],
              'strict_rgb_equality_qualified': False, 'native_equivalence_qualified': False}
    start = time.monotonic()
    model = sim = None
    counter = 0
    events = (run / 'events.jsonl').open('x')

    def event(value):
        events.write(json.dumps(value, allow_nan=False) + '\n')
        events.flush()
        print(json.dumps(value, allow_nan=False), flush=True)

    def generate(obs, seed, phase):
        nonlocal counter
        if time.monotonic() - start > protocol['coordinator_timeout_seconds']:
            raise TimeoutError('Overall block cap reached')
        counter += 1
        result = model.ask({'kind': 'generate', 'observation': obs['observation'],
                            'candidate': f'candidate{counter:05d}', 'seed': seed})
        report['model_calls'].append({'phase': phase, 'observation': obs['observation'], **result})
        return result

    def step(obs, candidate, count):
        return sim.ask({'kind': 'step', 'candidate': candidate['candidate'],
                        'candidate_input_digest': candidate['manifest']['input_digest'],
                        'current_input_digest': obs['observation_manifest']['digest'], 'steps': count})

    def snapshot(job):
        return (json.loads((ARTIFACTS / job / 'initial-private-state.json').read_text()),
                json.loads((ARTIFACTS / job / 'initial-physics.json').read_text()))

    try:
        for origin in origins:
            phase = f'e{origin}-anchor'
            session = phase
            sim = Worker(run, run_id, phase, 'simulator', session, origin)
            anchor = sim.ready()
            require_observation_origin(anchor['observation_manifest'], origin)
            reference_private, reference_physics = snapshot(sim.job)
            origin_row = {'anchor': anchor, 'anchor_job': sim.job, 'proposals': {}, 'sensitivity_proposals': {}}
            report['origins'][str(origin)] = origin_row
            sim.close()
            sim = None
            if anchor['initial_success']:
                raise RuntimeError('Declared task is already successful at an anchor; no substitute origin')
            repetitions = [(s, False) for s in streams]
            if origin in protocol['technical_duplicate_origins']:
                repetitions.append((protocol['technical_duplicate_seed'], True))
            for repeat, (stream, technical) in enumerate(repetitions):
                phase = f'e{origin}-r{repeat}'
                model = Worker(run, run_id, phase, 'model')
                ready = model.ready()
                event({'phase': phase, 'event': 'model_ready', 'load_seconds': ready['load_seconds']})
                if repeat == 0:
                    for candidate in candidates:
                        origin_row['proposals'][str(candidate)] = generate(anchor, candidate, phase)
                    publish(run / f'origin-{origin}-proposals.json', origin_row)
                order = candidates[repeat % len(candidates):] + candidates[:repeat % len(candidates)]
                for candidate_seed in order:
                    session = f'e{origin}-c{candidate_seed}-r{repeat}'
                    sim = Worker(run, run_id, phase, 'simulator', session, origin, anchor['observation'])
                    obs = sim.ready()
                    require_observation_origin(obs['observation_manifest'], origin)
                    private, physics = snapshot(sim.job)
                    check = admit_start(reference_private, reference_physics, private, physics, obs['image_comparison'], protocol)
                    row = {'origin': origin, 'candidate_seed': candidate_seed, 'continuation_seed': stream,
                           'repeat': repeat, 'technical_duplicate': technical, 'sim_job': sim.job,
                           'initial_observation': obs['observation'], 'initial_check': check,
                           'valid_start': check['development_admitted'] and not obs['initial_success'],
                           'success': None, 'completed': False, 'nominal32_image_available': False}
                    report['branches'].append(row)
                    if row['valid_start']:
                        if not origin_row['sensitivity_proposals']:
                            for candidate in candidates:
                                origin_row['sensitivity_proposals'][str(candidate)] = generate(obs, candidate, phase)
                            origin_row['sensitivity_input'] = obs['observation']
                            publish(run / f'origin-{origin}-sensitivity.json', origin_row['sensitivity_proposals'])
                        proposal = origin_row['proposals'][str(candidate_seed)]
                        obs = step(obs, proposal, 32)
                        row['nominal32_image_available'] = obs['total_actions'] == 32
                        row['nominal_receipt'] = obs
                        while not obs['terminal']:
                            proposal = generate(obs, stream, phase)
                            obs = step(obs, proposal, min(16, 500 - obs['total_actions']))
                            event({'session': session, 'actions': obs['total_actions'], 'success': obs['success']})
                    sim.close()
                    episode = json.loads((ARTIFACTS / sim.job / 'episode.json').read_text())
                    row.update(success=episode['success'] if row['valid_start'] else None,
                               completed=episode['completed'] if row['valid_start'] else False,
                               actions=episode['actions_executed'])
                    sim = None
                    publish(run / f'{session}.json', row)
                    event({'session': session, 'event': 'episode_finished', 'valid_start': row['valid_start'],
                           'success': row['success'], 'actions': row['actions']})
                model.close()
                model = None
            origin_row['outcome_summary'] = summarize_origin(
                [r for r in report['branches'] if r['origin'] == origin], candidates, streams,
                {c: origin_row['proposals'][str(c)]['manifest']['value'] for c in candidates})
            publish(run / f'origin-{origin}-completed.json', origin_row)
        report['status'] = 'completed'
    except (Exception, KeyboardInterrupt) as exc:
        report.update(status='incomplete', error=repr(exc))
        raise
    finally:
        for worker in [sim, model]:
            if worker is not None:
                try:
                    worker.close()
                except Exception as exc:
                    report.setdefault('cleanup_errors', []).append(repr(exc))
        report['seconds'] = time.monotonic() - start
        publish(run / 'result.json', report)
        events.close()


if __name__ == '__main__':
    main()
