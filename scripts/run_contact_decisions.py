"""Execute only the fixed four-origin, at most36-branch later-decision pilot."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.comparison import admit_start, summarize_origin
from wmd.contact_decisions import actions_digest, require_boundary, validate_prefix, validate_trace
from wmd.pilot_exchange import label, publish
from run_dgx_pilot import Worker as PilotWorker

ARTIFACTS = ROOT / 'outputs/dgx_limits_2026-11-04'


class Worker(PilotWorker):
    def __init__(self, run, run_id, phase, role, session=None, seed=None, mode=None, reference=None):
        self.role, self.session = role, session
        self.job = label(f'cd-{run_id}-{phase}-model' if role == 'model' else f'cd-{run_id}-{session}-sim')
        base = run / phase
        self.control = base / 'model-control' if role == 'model' else base / 'sim-control' / session
        self.replies = base / 'model-replies' if role == 'model' else base / 'sim-replies' / session
        self.control.mkdir(parents=True, exist_ok=False)
        self.replies.mkdir(parents=True, exist_ok=False)
        self.index = 0
        command = [sys.executable, '-B', 'scripts/dgx_run.py', '--job-id', self.job,
                   '--image', 'torch' if role == 'model' else 'sim', '--gpu', '2' if role == 'model' else '1',
                   '--cpu-offset', '2' if role == 'model' else '0', '--timeout', '1500' if role == 'model' else '700',
                   '--contact-root', str(run), '--contact-role', role, '--contact-phase', phase]
        if role == 'model':
            command += ['--models', '--reference', 'bfloat16']
        else:
            command += ['--kitchen', '--readonly-xml', '--context-cleanup', '--contact-session', session]
        command += ['diagnostics/contact_decisions_2026-11-08/worker.py', role]
        if role == 'simulator':
            command += ['--seed', str(seed), '--session', session, '--mode', mode]
            if reference:
                command += ['--reference-observation', reference]
        self.stdout = (run / (self.job + '.stdout.log')).open('x')
        self.stderr = (run / (self.job + '.stderr.log')).open('x')
        self.proc = subprocess.Popen(command, cwd=ROOT, stdout=self.stdout, stderr=self.stderr)


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Contact pilot interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-id', default='contact-01')
    p.add_argument('--resume-prefix-from', choices=['contact-01'])
    args = p.parse_args()
    if ROOT != Path('/raid/users_data/nsassy/World-Model-Decisions') or os.getuid() != 1005:
        raise RuntimeError('Declared DGX RAID account required')
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip():
        raise RuntimeError('Refuse to launch from a dirty source tree')
    run_id = label(args.run_id)
    if len(run_id) > 16:
        raise ValueError('Run ID too long')
    protocol_file = ROOT / 'configs/contact-decisions-2026-11-08.json'
    protocol = json.loads(protocol_file.read_text())
    if (protocol['environment_seeds'] != [206, 207, 208, 209] or protocol['decision_action_index'] != 240 or
            protocol['candidate_seeds'] != [195, 196, 197] or protocol['continuation_seeds'] != [195, 196, 197] or
            protocol['max_episode_actions'] != 500 or protocol['primary_branches_maximum'] != 36):
        raise ValueError('Frozen protocol changed; audit the runner')
    cpus = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0, cpus[:4])
    run = ROOT / 'outputs/contact_decisions_2026-11-08' / run_id
    run.mkdir(parents=True, exist_ok=False)
    for name in ['observations', 'candidates', 'prefixes']:
        (run / name).mkdir()
    resumed = None
    deadline = time.time() + 14400
    if args.resume_prefix_from:
        from wmd.comparison_execution import bundle
        previous = ROOT/'outputs/contact_decisions_2026-11-08'/args.resume_prefix_from
        old_spec = json.loads((previous/'run.json').read_text())
        old = json.loads((previous/'result.json').read_text())
        old_job = ROOT/'outputs/jobs/contact-pilot-20261108-01'
        job_spec = json.loads((old_job/'job.json').read_text())
        if (old_spec['source_commit'] != '2cd54202baf397bc46658801d31b69475502f719' or
                old_spec['protocol_sha256'] != sha256_file(protocol_file) or old['status'] != 'incomplete' or
                old['origins'] or old['branches'] or len(old['model_calls']) != 15 or
                old.get('error') != "ValueError('Command, timing, suffix or first-success trace mismatch')" or
                json.loads((old_job/'result.json').read_text())['state'] != 'failed'):
            raise ValueError('Resume is only for the preserved pre-branch clock-audit failure')
        deadline = datetime.fromisoformat(job_spec['created_at']).timestamp() + 14400
        for folder, schema in [('observations','wmd.observation.v1'),('candidates','wmd.candidate.v1')]:
            for source in (previous/folder).iterdir():
                bundle(source,schema)
                if source.is_symlink() or any(p.is_symlink() for p in source.iterdir()):
                    raise ValueError('Unsafe preserved prefix bundle')
                shutil.copytree(source,run/folder/source.name)
        replies = previous/'e206-r0/sim-replies/e206-anchor'
        initial = json.loads((replies/'ready.json').read_text())
        receipts = [json.loads((replies/f'{i:06d}.json').read_text()) for i in range(1,16)]
        resumed = {'initial': initial, 'anchor': receipts[-1],
                   'prefix_chunks':[{'candidate':p['candidate'],'manifest':p['manifest'],'receipt':r}
                                    for p,r in zip(old['model_calls'],receipts)],
                   'anchor_job':'cd-contact-01-e206-anchor-sim','model_calls':old['model_calls'],
                   'previous_result_sha256':sha256_file(previous/'result.json')}
    code = ['scripts/run_contact_decisions.py', 'scripts/dgx_run.py', 'diagnostics/contact_decisions_2026-11-08/worker.py',
            'diagnostics/comparison_bank_2026-11-05/worker.py', 'src/wmd/contact_decisions.py', 'src/wmd/pilot_snapshot.py',
            'scripts/run_dgx_pilot.py', 'src/wmd/pilot_rules.py', 'src/wmd/jobs.py',
            'src/wmd/observation_bundle.py', 'src/wmd/candidate_bundle.py',
            'src/wmd/pilot_exchange.py', 'src/wmd/comparison.py', 'src/wmd/adapters/cosmos.py', 'src/wmd/adapters/robocasa.py']
    frozen = {f: sha256_file(ROOT / f) for f in code + [str(protocol_file.relative_to(ROOT))]}
    publish(run / 'run.json', {'protocol': protocol, 'protocol_sha256': sha256_file(protocol_file),
                              'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                              'source_status': '', 'frozen_files': frozen,
                              'preserved_prefix_source': args.resume_prefix_from,
                              'previous_result_sha256':resumed['previous_result_sha256'] if resumed else None,
                              'absolute_execution_deadline_epoch':deadline})
    report = {'status': 'running', 'origins': {}, 'branches': [], 'model_calls': [],
              'native_equivalence_qualified': False, 'strict_rgb_equality_qualified': False}
    start = time.monotonic()
    model = sim = None
    counter = 15 if resumed else 0
    if resumed:
        report['model_calls'] = resumed['model_calls'][:]
    events = (run / 'events.jsonl').open('x')

    def event(row):
        row['elapsed_seconds'] = time.monotonic() - start
        events.write(json.dumps(row, allow_nan=False) + '\n')
        events.flush()
        print(json.dumps(row, allow_nan=False), flush=True)

    def frozen_check():
        if time.time() > deadline or any(sha256_file(ROOT / f) != digest for f, digest in frozen.items()):
            raise RuntimeError('Coordinator time limit or source-integrity check failed')

    def generate(obs, seed, phase):
        nonlocal counter
        frozen_check()
        if counter >= 624:
            raise RuntimeError('Total model query cap reached')
        counter += 1
        result = model.ask({'kind': 'generate', 'observation': obs['observation'],
                            'candidate': f'candidate{counter:05d}', 'seed': seed})
        report['model_calls'].append({'phase': phase, 'observation': obs['observation'], **result})
        return result

    def step(obs, proposal, count):
        return sim.ask({'kind': 'step', 'candidate': proposal['candidate'],
                        'candidate_input_digest': proposal['manifest']['input_digest'],
                        'current_input_digest': obs['observation_manifest']['digest'], 'steps': count})

    def state(job, boundary=''):
        base = ARTIFACTS / job / boundary
        return (json.loads((base / 'initial-private-state.json').read_text()),
                json.loads((base / 'initial-physics.json').read_text()))

    def audit_job(job, prefix):
        base = ARTIFACTS / job
        terminal = json.loads((ROOT / 'outputs/jobs' / job / 'result.json').read_text())
        episode = json.loads((base / 'episode.json').read_text())
        steps = [json.loads(line) for line in (base / 'steps.jsonl').read_text().splitlines()]
        if terminal['state'] != 'succeeded' or episode['actions_executed'] != len(steps):
            raise ValueError('Worker did not terminate cleanly or trace count differs')
        return episode, validate_trace(steps, prefix, episode['completed'], episode['success'],
                                       json.loads((base/'initial-physics.json').read_text())['time'])

    try:
        for origin in protocol['environment_seeds']:
            frozen_check()
            phase = f'e{origin}-r0'
            model = Worker(run, run_id, phase, 'model')
            ready = model.ready()
            event({'event': 'model_ready', 'phase': phase, 'load_seconds': ready['load_seconds']})
            if resumed and origin == 206:
                initial = resumed['initial']
                obs = resumed['anchor']
                prefix_chunks = resumed['prefix_chunks']
                prefix_actions = [s['actual_action'][:7] for c in prefix_chunks for s in c['receipt']['steps']]
                anchor_job = resumed['anchor_job']
            else:
                sim = Worker(run, run_id, phase, 'simulator', f'e{origin}-anchor', origin, 'anchor')
                initial = sim.ready()
                obs = initial
                prefix_actions = []
                prefix_chunks = []
                anchor_job = sim.job
            require_boundary(initial['observation_manifest'], origin, 0)
            if initial['initial_success']:
                raise ValueError('Task unexpectedly successful at fresh reset; retain as setup error')
            initial_private, initial_physics = state(anchor_job)
            while obs.get('total_actions', 0) < 240 and not obs.get('terminal', obs['initial_success'] if 'initial_success' in obs else False):
                proposal = generate(obs, 195, phase)
                obs = step(obs, proposal, 16)
                prefix_actions.extend(s['actual_action'][:7] for s in obs['steps'])
                prefix_chunks.append({'candidate': proposal['candidate'], 'manifest': proposal['manifest'], 'receipt': obs})
                event({'event': 'prefix', 'origin': origin, 'actions': obs['total_actions'], 'success': obs['success']})
            if sim:
                sim.close()
                sim = None
            episode, prefix_audit = audit_job(anchor_job, prefix_actions)
            origin_row = {'anchor_job': anchor_job, 'initial': initial, 'anchor': obs, 'prefix_audit': prefix_audit,
                          'prefix_chunks': prefix_chunks, 'proposals': {}, 'sensitivity_proposals': {}}
            report['origins'][str(origin)] = origin_row
            if resumed and origin == 206:
                origin_row['prefix_reused_from'] = 'contact-01'
            if episode['success'] or len(prefix_actions) != 240:
                origin_row['status'] = 'prefix_success_no_decision' if episode['success'] else 'prefix_unavailable'
                origin_row['prefix_success'] = episode['success']
                for repeat, stream in enumerate(protocol['continuation_seeds']):
                    for candidate in protocol['candidate_seeds']:
                        report['branches'].append({'origin': origin, 'candidate_seed': candidate, 'continuation_seed': stream,
                            'repeat': repeat, 'technical_duplicate': False, 'valid_start': False, 'completed': False,
                            'success': None, 'unavailable_reason': origin_row['status'], 'nominal32_image_available': False})
                model.close()
                model = None
                publish(run / f'origin-{origin}-completed.json', origin_row)
                continue
            require_boundary(obs['observation_manifest'], origin, 240)
            decision_private, decision_physics = state(anchor_job, 'decision')
            prefix = {'origin': origin, 'decision_action_index': 240, 'actions': prefix_actions,
                      'actions_sha256': actions_digest(prefix_actions), 'initial_observation': initial['observation'],
                      'decision_observation': obs['observation']}
            validate_prefix(prefix, origin)
            publish(run / 'prefixes' / f'origin{origin}.json', prefix)
            for candidate in protocol['candidate_seeds']:
                origin_row['proposals'][str(candidate)] = generate(obs, candidate, phase)
            publish(run / f'origin-{origin}-proposals.json', origin_row)
            anchor = obs
            for repeat, stream in enumerate(protocol['continuation_seeds']):
                if repeat:
                    phase = f'e{origin}-r{repeat}'
                    model = Worker(run, run_id, phase, 'model')
                    model.ready()
                candidates = protocol['candidate_seeds']
                order = candidates[repeat:] + candidates[:repeat]
                for candidate in order:
                    frozen_check()
                    session = f'e{origin}-c{candidate}-r{repeat}'
                    sim = Worker(run, run_id, phase, 'simulator', session, origin, 'branch', anchor['observation'])
                    obs = sim.ready()
                    require_boundary(obs['initial_observation_manifest'], origin, 0)
                    p0, x0 = state(sim.job)
                    reset_check = admit_start(initial_private, initial_physics, p0, x0, obs['initial_image_comparison'], protocol)
                    check = {'development_admitted': False, 'reason': 'decision boundary not reached'}
                    if obs['total_actions'] == 240 and not obs['initial_success']:
                        require_boundary(obs['observation_manifest'], origin, 240)
                        priv, phy = state(sim.job, 'decision')
                        check = admit_start(decision_private, decision_physics, priv, phy, obs['image_comparison'], protocol)
                    row = {'origin': origin, 'candidate_seed': candidate, 'continuation_seed': stream, 'repeat': repeat,
                           'technical_duplicate': False, 'sim_job': sim.job, 'reset_check': reset_check,
                           'initial_check': check, 'decision_observation': obs['observation'],
                           'valid_start': reset_check['development_admitted'] and check['development_admitted'],
                           'success': None, 'completed': False, 'nominal32_image_available': False}
                    report['branches'].append(row)
                    publish(run / f'{session}-admission.json', row)
                    if row['valid_start']:
                        if not origin_row['sensitivity_proposals']:
                            for seed in candidates:
                                origin_row['sensitivity_proposals'][str(seed)] = generate(obs, seed, phase)
                            origin_row['sensitivity_input'] = obs['observation']
                        proposal = origin_row['proposals'][str(candidate)]
                        obs = step(obs, proposal, 32)
                        row['nominal_receipt'] = obs
                        row['nominal32_image_available'] = obs['total_actions'] == 272
                        while not obs['terminal']:
                            proposal = generate(obs, stream, phase)
                            obs = step(obs, proposal, min(16, 500 - obs['total_actions']))
                    sim.close()
                    episode, trace_audit = audit_job(sim.job, prefix_actions)
                    row.update(success=episode['success'] if row['valid_start'] else None,
                               completed=episode['completed'] if row['valid_start'] else False,
                               actions=episode['actions_executed'], trace_audit=trace_audit)
                    sim = None
                    publish(run / f'{session}.json', row)
                    event({'event': 'branch_finished', **{k: row[k] for k in ['origin','candidate_seed','continuation_seed','valid_start','success','actions']}})
                model.close()
                model = None
            origin_row['outcome_summary'] = summarize_origin([r for r in report['branches'] if r['origin'] == origin],
                    candidates, protocol['continuation_seeds'], {c: origin_row['proposals'][str(c)]['manifest']['value'] for c in candidates})
            origin_row['status'] = 'completed'
            publish(run / f'origin-{origin}-completed.json', origin_row)
        if len(report['branches']) != 36:
            raise ValueError('Incomplete frozen slot inventory')
        report['status'] = 'completed'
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
