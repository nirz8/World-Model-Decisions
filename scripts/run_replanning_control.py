"""Execute only the authorized24 cached-tail versus fresh-plan branches."""
import argparse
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
from wmd.comparison import admit_start
from wmd.comparison_execution import bundle
from wmd.contact_decisions import require_boundary, validate_prefix, validate_trace
from wmd.core import digest
from wmd.pilot_exchange import label, publish
from wmd.replanning import ARMS, summarize, validate_fragment
from run_dgx_pilot import Worker as PilotWorker

ARTIFACTS = ROOT / 'outputs/dgx_limits_2026-11-04'


def read(path):
    return json.loads(path.read_text())


class Worker(PilotWorker):
    def __init__(self, run, run_id, phase, role, session=None, seed=None, arm=None, reference=None):
        self.role, self.session = role, session
        self.job = label(f'rp-{run_id}-{phase}-model' if role == 'model' else f'rp-{run_id}-{session}-sim')
        base = run / phase
        self.control = base / 'model-control' if role == 'model' else base / 'sim-control' / session
        self.replies = base / 'model-replies' if role == 'model' else base / 'sim-replies' / session
        self.control.mkdir(parents=True, exist_ok=False)
        self.replies.mkdir(parents=True, exist_ok=False)
        self.index = 0
        command = [sys.executable, '-B', 'scripts/dgx_run.py', '--job-id', self.job,
                   '--image', 'torch' if role == 'model' else 'sim', '--gpu', '2' if role == 'model' else '1',
                   '--cpu-offset', '2' if role == 'model' else '0', '--timeout', '1500' if role == 'model' else '700',
                   '--replanning-root', str(run), '--replanning-role', role, '--replanning-phase', phase]
        if role == 'model':
            command += ['--models', '--reference', 'bfloat16']
        else:
            command += ['--kitchen', '--readonly-xml', '--context-cleanup', '--replanning-session', session]
        command += ['diagnostics/replanning_control_2026-11-09/worker.py', role]
        if role == 'simulator':
            command += ['--seed', str(seed), '--session', session, '--arm', arm, '--reference-observation', reference]
        self.stdout = (run / (self.job + '.stdout.log')).open('x')
        self.stderr = (run / (self.job + '.stderr.log')).open('x')
        self.proc = subprocess.Popen(command, cwd=ROOT, stdout=self.stdout, stderr=self.stderr)


def prepare(run, protocol):
    """Copy verified immutable legal sources and analyst-only state references."""
    source = ROOT / 'outputs/contact_decisions_2026-11-08' / protocol['source_run']
    if sha256_file(source / 'result.json') != protocol['source_result_sha256']:
        raise ValueError('Completed source bank identity changed')
    result = read(source / 'result.json')
    if (result['status'] != 'completed' or len(result['branches']) != 36 or
            read(ROOT / 'outputs/jobs/contact-pilot-20261108-02/result.json')['state'] != 'succeeded'):
        raise ValueError('Source bank is not the completed audited pilot')
    sources = {}
    for origin in protocol['environment_seeds']:
        record = result['origins'][str(origin)]
        prior = record['prefix_chunks'][-1]
        prior_input = record['prefix_chunks'][-2]['receipt']
        if (prior['receipt']['total_actions'] != 240 or prior['receipt']['steps_executed'] != 16 or
                prior_input['total_actions'] != 224 or record['anchor']['total_actions'] != 240 or
                read(ROOT / 'outputs/jobs' / label(record['anchor_job']) / 'result.json')['state'] != 'succeeded'):
            raise ValueError('Cached prefix/source timestamps differ')
        prefix = read(source / 'prefixes' / f'origin{origin}.json')
        validate_prefix(prefix, origin)
        publish(run / 'prefixes' / f'origin{origin}.json', prefix)
        initial = record['initial']
        anchor = record['anchor']
        for obs, boundary in [(initial, 0), (prior_input, 224), (anchor, 240)]:
            name = label(obs['observation'])
            manifest = bundle(source / 'observations' / name, 'wmd.observation.v1')
            require_boundary(manifest, origin, boundary)
            if manifest != obs['observation_manifest']:
                raise ValueError('Source observation manifest differs')
            target = run / 'observations' / name
            if not target.exists():
                shutil.copytree(source / 'observations' / name, target)
        if prefix['initial_observation'] != initial['observation'] or prefix['decision_observation'] != anchor['observation']:
            raise ValueError('Prefix references differ from admitted anchor')
        fragments = {}
        for arm, (boundary, offset) in ARMS.items():
            proposal = prior if arm == 'old_tail' else record['proposals']['195']
            observation = prior_input if arm == 'old_tail' else anchor
            manifest = bundle(source / 'candidates' / label(proposal['candidate']), 'wmd.candidate.v1')
            if (manifest != proposal['manifest'] or manifest['input_digest'] != observation['observation_manifest']['digest'] or
                    manifest['seed'] != 195):
                raise ValueError('Cached fragment source conditioning differs')
            name = f'cached-e{origin}-{arm}'
            shutil.copytree(source / 'candidates' / proposal['candidate'], run / 'candidates' / name)
            fragment = {'schema_version': 'wmd.cached-fragment.v1', 'origin': origin, 'arm': arm,
                        'decision_action_index': 240, 'source_action_index': boundary, 'offset': offset, 'steps': 16,
                        'candidate': name, 'candidate_digest': manifest['digest'], 'candidate_input_digest': manifest['input_digest'],
                        'source_observation': observation['observation'], 'source_result_sha256': protocol['source_result_sha256']}
            fragment['digest'] = digest(fragment)
            validate_fragment(fragment, origin, manifest)
            publish(run / 'fragments' / f'origin{origin}-{arm}.json', fragment)
            fragments[arm] = fragment
        for boundary in ['', 'decision']:
            base = ARTIFACTS / record['anchor_job'] / boundary
            for file in ['initial-private-state.json', 'initial-physics.json']:
                dest = run / 'references' / f'origin{origin}' / boundary / file
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(base / file, dest)
        sources[str(origin)] = {'anchor_job': record['anchor_job'], 'initial': initial, 'anchor': anchor, 'fragments': fragments}
    publish(run / 'sources.json', sources)
    return sources


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Replanning control interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-id', default='replan-01')
    args = p.parse_args()
    if ROOT != Path('/raid/users_data/nsassy/World-Model-Decisions') or os.getuid() != 1005:
        raise RuntimeError('Declared DGX RAID account required')
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip():
        raise RuntimeError('Refuse dirty source')
    run_id = label(args.run_id)
    if len(run_id) > 16:
        raise ValueError('Run ID too long')
    protocol_file = ROOT / 'configs/replanning-control-2026-11-09.json'
    protocol = read(protocol_file)
    if (protocol['environment_seeds'] != [206, 207, 208, 209] or protocol['arms'] != list(ARMS) or
            protocol['continuation_seeds'] != [195, 196, 197] or protocol['primary_branches_maximum'] != 24 or
            protocol['model_queries_total_maximum'] != 384 or protocol['max_episode_actions'] != 500):
        raise ValueError('Frozen allocation changed')
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])
    run = ROOT / 'outputs/replanning_control_2026-11-09' / run_id
    run.mkdir(parents=True, exist_ok=False)
    for name in ['observations', 'candidates', 'prefixes', 'fragments', 'references']:
        (run / name).mkdir()
    sources = prepare(run, protocol)
    code = subprocess.check_output(['git', 'ls-files', 'src', 'scripts', 'configs'], text=True, cwd=ROOT).splitlines()
    code += ['diagnostics/replanning_control_2026-11-09/worker.py', 'diagnostics/comparison_bank_2026-11-05/worker.py']
    frozen = {str(path.relative_to(ROOT)): sha256_file(path) for path in
              [*(ROOT / f for f in code), *(f for folder in ['observations', 'candidates', 'prefixes', 'fragments', 'references']
                                          for f in (run / folder).rglob('*') if f.is_file())]}
    deadline = time.time() + 10800
    publish(run / 'run.json', {'protocol': protocol, 'protocol_sha256': sha256_file(protocol_file),
                              'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True, cwd=ROOT).strip(),
                              'frozen_files': frozen, 'absolute_execution_deadline_epoch': deadline})
    report = {'status': 'running', 'branches': [
        {'origin': origin, 'arm': arm, 'continuation_seed': stream, 'repeat': repeat,
         'valid_start': False, 'completed': False, 'success': None, 'status': 'not_started'}
        for origin in protocol['environment_seeds'] for repeat, stream in enumerate(protocol['continuation_seeds']) for arm in ARMS],
        'model_calls': [], 'origins': sources}
    model = sim = None
    counter = 0
    start = time.monotonic()
    events = (run / 'events.jsonl').open('x')

    def event(row):
        row['elapsed_seconds'] = time.monotonic() - start
        events.write(json.dumps(row, allow_nan=False) + '\n')
        events.flush()
        print(json.dumps(row, allow_nan=False), flush=True)

    def frozen_check():
        if time.time() > deadline or any(sha256_file(ROOT / f) != h for f, h in frozen.items()):
            raise RuntimeError('Deadline or frozen-source check failed')

    def state(base):
        return read(base / 'initial-private-state.json'), read(base / 'initial-physics.json')

    try:
        for origin in protocol['environment_seeds']:
            reference = sources[str(origin)]
            prefix = validate_prefix(read(run / 'prefixes' / f'origin{origin}.json'), origin)
            for repeat, stream in enumerate(protocol['continuation_seeds']):
                frozen_check()
                phase = f'e{origin}-r{repeat}'
                model = Worker(run, run_id, phase, 'model')
                ready = model.ready()
                event({'event': 'model_ready', 'phase': phase, 'load_seconds': ready['load_seconds']})
                arms = list(ARMS) if repeat % 2 == 0 else list(reversed(ARMS))
                for arm in arms:
                    frozen_check()
                    row = next(r for r in report['branches'] if (r['origin'], r['arm'], r['repeat']) == (origin, arm, repeat))
                    session = f'e{origin}-{arm}-r{repeat}'
                    sim = Worker(run, run_id, phase, 'simulator', session, origin, arm, reference['anchor']['observation'])
                    row.update(status='started', sim_job=sim.job)
                    obs = sim.ready()
                    require_boundary(obs['initial_observation_manifest'], origin, 0)
                    base = ARTIFACTS / sim.job
                    reset = admit_start(*state(run / 'references' / f'origin{origin}'), *state(base), obs['initial_image_comparison'], protocol)
                    decision = {'development_admitted': False, 'reason': 'decision boundary unavailable'}
                    if obs['total_actions'] == 240 and not obs['initial_success']:
                        require_boundary(obs['observation_manifest'], origin, 240)
                        decision = admit_start(*state(run / 'references' / f'origin{origin}' / 'decision'),
                                               *state(base / 'decision'), obs['image_comparison'], protocol)
                    row.update(reset_check=reset, decision_check=decision, decision_observation=obs['observation'],
                               valid_start=reset['development_admitted'] and decision['development_admitted'])
                    publish(run / f'{session}-admission.json', row)
                    if row['valid_start']:
                        fragment = reference['fragments'][arm]
                        obs = sim.ask({'kind': 'fragment', 'current_input_digest': obs['observation_manifest']['digest'],
                                       'fragment_digest': fragment['digest']})
                        row['fragment_receipt'] = obs
                        event({'event': 'fragment_executed', 'origin': origin, 'arm': arm, 'stream': stream,
                               'actions': obs['total_actions'], 'success': obs['success']})
                        while not obs['terminal']:
                            frozen_check()
                            if counter >= 384:
                                raise RuntimeError('Total query cap reached')
                            counter += 1
                            proposal = model.ask({'kind': 'generate', 'observation': obs['observation'],
                                                  'candidate': f'continuation{counter:05d}', 'seed': stream})
                            report['model_calls'].append({'phase': phase, 'session': session, 'observation': obs['observation'], **proposal})
                            obs = sim.ask({'kind': 'step', 'candidate': proposal['candidate'],
                                           'candidate_input_digest': proposal['manifest']['input_digest'],
                                           'current_input_digest': obs['observation_manifest']['digest'],
                                           'steps': min(16, 500 - obs['total_actions'])})
                    sim.close()
                    episode = read(base / 'episode.json')
                    steps = [json.loads(line) for line in (base / 'steps.jsonl').read_text().splitlines()]
                    if (read(ROOT / 'outputs/jobs' / sim.job / 'result.json')['state'] != 'succeeded' or
                            len(steps) != episode['actions_executed']):
                        raise ValueError('Worker terminal/trace mismatch')
                    trace = validate_trace(steps, prefix, episode['completed'], episode['success'], state(base)[1]['time'])
                    row.update(success=episode['success'] if row['valid_start'] else None,
                               completed=episode['completed'] if row['valid_start'] else False,
                               actions=len(steps), trace_audit=trace, status='finished')
                    sim = None
                    publish(run / f'{session}.json', row)
                    event({'event': 'branch_finished', **{k: row[k] for k in ['origin', 'arm', 'continuation_seed', 'valid_start', 'success', 'actions']}})
                model.close()
                if read(ROOT / 'outputs/jobs' / model.job / 'result.json')['state'] != 'succeeded':
                    raise ValueError('Model phase did not stop cleanly')
                model = None
            publish(run / f'origin-{origin}-completed.json', summarize([r for r in report['branches'] if r['origin'] == origin])['origins'][str(origin)])
        if len(report['branches']) != 24 or any(r['status'] != 'finished' for r in report['branches']):
            raise ValueError('Incomplete frozen slot inventory')
        report.update(status='completed', summary=summarize(report['branches']))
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
