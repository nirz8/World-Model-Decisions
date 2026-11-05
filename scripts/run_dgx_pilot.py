"""Execute the frozen pilot on DGX, with owned, bounded isolated workers."""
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
from wmd.pilot_exchange import label, publish, receive
from wmd.pilot_rules import held_out_repeat, next_prefix, valid_start

AUDITS = ROOT / 'outputs/dgx_limits_2026-11-04'


class Worker:
    def __init__(self, pilot, phase, role, session=None, seed=None):
        self.pilot, self.phase, self.role, self.session = pilot, phase, role, session
        suffix = 'model' if role == 'model' else session
        self.job = f'pilot-{phase}-{suffix}-20261105-01'
        base = pilot / phase
        self.control = base / 'model-control' if role == 'model' else base / 'sim-control' / session
        self.replies = base / 'model-replies' if role == 'model' else base / 'sim-replies' / session
        self.control.mkdir(parents=True, exist_ok=False)
        self.replies.mkdir(parents=True, exist_ok=False)
        self.index = 0
        cmd = [sys.executable, '-B', 'scripts/dgx_run.py', '--job-id', self.job,
               '--image', 'torch' if role == 'model' else 'sim', '--gpu', '2' if role == 'model' else '1',
               '--cpu-offset', '2' if role == 'model' else '0', '--timeout', '1800' if role == 'model' else '700',
               '--pilot-root', str(pilot), '--pilot-role', role, '--pilot-phase', phase]
        if role == 'model':
            cmd += ['--models', '--reference', 'bfloat16']
        else:
            cmd += ['--kitchen', '--readonly-xml', '--context-cleanup', '--pilot-session', session]
        cmd += ['diagnostics/dgx_pilot_2026-11-05/worker.py', role]
        if role == 'model':
            cmd += ['--limit', '96' if phase == 'competence' else '122']
        else:
            cmd += ['--seed', str(seed), '--session', session]
        self.stdout = (pilot / (self.job + '.stdout.log')).open('x')
        self.stderr = (pilot / (self.job + '.stderr.log')).open('x')
        # Stay in the coordinator's owned job group. On an outer timeout its
        # SIGTERM reaches every driver; each driver's execute() handler cleans
        # up its separate owned Singularity process group.
        self.proc = subprocess.Popen(cmd, cwd=ROOT, stdout=self.stdout, stderr=self.stderr)

    def check(self):
        if self.proc.poll() is not None:
            raise RuntimeError(f'{self.job} exited {self.proc.returncode}; inspect its recorded logs')

    def ready(self):
        return receive(self.replies / 'ready.json', 150, self.check)

    def ask(self, command):
        self.index += 1
        filename = f'{self.index:06d}.json'
        publish(self.control / filename, command)
        return receive(self.replies / filename, 150, self.check)

    def close(self):
        try:
            if self.proc.poll() is None:
                self.ask({'kind': 'stop'})
                self.proc.wait(timeout=30)
        except Exception:
            if self.proc.poll() is None:
                # This exact owned Popen runs wmd.jobs.execute, whose SIGTERM
                # handler stops its own Singularity process group.
                self.proc.send_signal(signal.SIGTERM)
                self.proc.wait(timeout=15)
        finally:
            self.stdout.close()
            self.stderr.close()


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Pilot interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    args = p.parse_args()
    assert ROOT == Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid() == 1005
    run = args.run.resolve(strict=True)
    assert run.is_relative_to(ROOT / 'outputs/dgx_pilot_2026-11-05')
    protocol = json.loads((ROOT / 'configs/dgx-pilot-2026-11-05.json').read_text())
    assert protocol['environment_seeds'] == [195, 196, 197]
    assert protocol['max_episode_actions'] == 500 and protocol['candidate_repeats'] == 2
    audit = json.loads((run / 'audit.json').read_text())
    references = json.loads((run / 'audit-reference.json').read_text())
    for job, files in audit['source_files'].items():
        label(job)
        for name, digest in files.items():
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            assert sha256_file(AUDITS / job / name) == digest
    for directory in ['observations', 'candidates']:
        (run / directory).mkdir()
    start = time.monotonic()
    publish(run / 'run.json', {'protocol_sha256': sha256_file(ROOT / 'configs/dgx-pilot-2026-11-05.json'),
                               'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                               'candidate_origin_before_competence_outcomes': audit['candidate_origin'],
                               'native_equivalence_qualified': False})
    report = {'status': 'running', 'competence': [], 'branches': [], 'candidate_origin': audit['candidate_origin'],
              'model_calls': {}, 'native_equivalence_qualified': False, 'main_E1_ready': False}
    model = sim = None
    generation_index = 0

    def generate(phase, obs, seed):
        nonlocal generation_index
        if time.monotonic() - start > 4500:
            raise TimeoutError('Overall pilot cap reached')
        generation_index += 1
        result = model.ask({'kind': 'generate', 'observation': obs['observation'],
                            'candidate': f'{phase}-candidate{generation_index:04d}', 'seed': seed})
        report['model_calls'].setdefault(phase, []).append({k: result[k] for k in ['candidate', 'seconds', 'peak_allocated_bytes']})
        return result

    def current_start(seed):
        private = json.loads((AUDITS / sim.job / 'initial-private-state.json').read_text())
        physics = json.loads((AUDITS / sim.job / 'initial-physics.json').read_text())
        return valid_start(references[str(seed)], private, physics)

    def step(obs, candidate, count):
        return sim.ask({'kind': 'step', 'candidate': candidate['candidate'],
                        'input_digest': obs['observation_manifest']['digest'], 'steps': count})

    def continue_episode(phase, obs, initial_count=0):
        count = initial_count
        while count < 500:
            candidate = generate(phase, obs, 195)
            obs = step(obs, candidate, next_prefix(count))
            count = obs['total_actions']
            print(json.dumps({'phase': phase, 'session': sim.session, 'actions': count, 'success': obs['success']}), flush=True)
            if obs['terminal']:
                break
        return obs

    try:
        model = Worker(run, 'competence', 'model')
        report['competence_model_ready'] = model.ready()
        for seed in (195, 196, 197):
            session = f'seed{seed}'
            sim = Worker(run, 'competence', 'simulator', session, seed)
            obs = sim.ready()
            row = {'environment_seed': seed, 'sim_job': sim.job, 'initial_check': current_start(seed), 'success': None}
            report['competence'].append(row)
            if obs['initial_success']:
                raise RuntimeError('Task already successful before any policy action')
            obs = continue_episode('competence', obs)
            sim.close()
            episode = json.loads((AUDITS / sim.job / 'episode.json').read_text())
            row.update(success=episode['success'], completed=episode['completed'], actions=episode['actions_executed'])
            sim = None
            publish(run / f'competence-{seed}.json', row)
        model.close()
        model = None
        origin = audit['candidate_origin']
        if origin is None:
            report['branch_status'] = 'skipped: no audit-eligible start'
        elif not any(row.get('success') is True for row in report['competence']):
            report['branch_status'] = 'skipped: no demonstrated competence on the frozen panel'
        else:
            model = Worker(run, 'branches', 'model')
            report['branches_model_ready'] = model.ready()
            ref = references[str(origin)]
            initial_name = 'frozen-origin'
            shutil.copytree(AUDITS / ref['observation_directory'], run / 'observations' / initial_name)
            manifest = json.loads((run / 'observations' / initial_name / 'manifest.json').read_text())
            initial = {'observation': initial_name, 'observation_manifest': manifest}
            proposals = {seed: generate('branches', initial, seed) for seed in (195, 196)}
            for repeat in (0, 1):
                for seed in (195, 196):
                    session = f'cand{seed}-r{repeat}'
                    sim = Worker(run, 'branches', 'simulator', session, origin)
                    obs = sim.ready()
                    check = current_start(origin)
                    row = {'candidate_seed': seed, 'repeat': repeat, 'sim_job': sim.job,
                           'initial_check': check, 'valid_start': check['valid'], 'success': None}
                    report['branches'].append(row)
                    if check['valid'] and not obs['initial_success']:
                        assert obs['observation_manifest']['digest'] == manifest['digest']
                        obs = step(obs, proposals[seed], 32)
                        row['nominal32_image_available'] = obs['steps_executed'] == 32
                        row['nominal_receipt'] = obs
                        if not obs['terminal']:
                            obs = continue_episode('branches', obs, obs['total_actions'])
                    sim.close()
                    episode = json.loads((AUDITS / sim.job / 'episode.json').read_text())
                    row.update(success=episode['success'] if check['valid'] else None,
                               completed=episode['completed'], actions=episode['actions_executed'])
                    sim = None
                    publish(run / f'{session}.json', row)
            report['branch_status'] = 'attempted frozen panel'
            model.close()
            model = None
        report['held_out_repeat'] = held_out_repeat(report['branches'])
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
        print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
