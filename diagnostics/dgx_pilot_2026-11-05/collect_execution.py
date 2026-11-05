"""Collect small job/command-contract evidence after the bounded pilot stops."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import publish


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    jobs, trajectories = {}, {}
    for directory in sorted((ROOT / 'outputs/jobs').glob('pilot-*-20261105-0[12]')):
        spec = json.loads((directory / 'job.json').read_text())
        result = directory / 'result.json'
        jobs[directory.name] = {'source_commit': spec['git_commit'], 'timeout_seconds': spec['timeout_seconds'],
                                'command': spec['argv'],
                                'result': json.loads(result.read_text()) if result.exists() else None}
        artifact = ROOT / 'outputs/dgx_limits_2026-11-04' / directory.name
        provenance = artifact / 'provenance.json'
        if provenance.exists():
            jobs[directory.name]['provenance'] = json.loads(provenance.read_text())
        episode_path = artifact / 'episode.json'
        if not episode_path.exists():
            continue
        episode = json.loads(episode_path.read_text())
        trace = artifact / 'steps.jsonl'
        rows = [json.loads(line) for line in trace.read_text().splitlines()]
        initial = json.loads((artifact / 'initial-physics.json').read_text())
        private = json.loads((artifact / 'initial-private-state.json').read_text())
        checks = {
            'row_count_matches_actions': len(rows) == episode['actions_executed'],
            'within500_actions': 0 <= len(rows) <= 500,
            'all_actual_commands12_finite': all(len(row['actual_action']) == 12 and
                                               all(math.isfinite(v) for v in row['actual_action']) for row in rows),
            'mobile_base_suffix_exact': all(row['actual_action'][7:] == [0., 0., 0., 0., -1.] for row in rows),
            'action_and_timestep_indices_match': all(row['episode_action_index'] == i and
                                                     row['step'] == private['timestep'] + i
                                                     for i, row in enumerate(rows, 1)),
            'no_actions_after_first_success': not any(row['success'] for row in rows[:-1]),
            'completed_outcome_is_observed': not episode['completed'] or
                                             (bool(rows) and (rows[-1]['success'] or len(rows) == 500)),
            'incomplete_outcome_stays_unknown': episode['completed'] or episode['success'] is None,
        }
        error = max((abs(row['sim_time'] - (initial['time'] + i / 20)) for i, row in enumerate(rows, 1)), default=0.)
        checks['20hz_simulation_time_matches'] = error <= 1e-10
        trajectories[directory.name] = {'actions': len(rows), 'completed': episode['completed'],
                                        'success': episode['success'], 'checks': checks,
                                        'max_sim_time_error_seconds': error,
                                        'trace_sha256': sha256_file(trace),
                                        'episode_sha256': sha256_file(episode_path)}
    model_mounts = {}
    for name, job in jobs.items():
        if '-model-' not in name:
            continue
        cmd = job['command']
        binds = [cmd[i + 1] for i, value in enumerate(cmd) if value == '--bind']
        pilot_binds = [value for value in binds if ':/pilot/' in value]
        targets = {value.split(':')[1]: value.split(':')[2] for value in pilot_binds}
        model_mounts[name] = {'pilot_mounts': pilot_binds,
                              'only_legal_exchange_mounted': targets == {'/pilot/observations': 'ro', '/pilot/candidates': 'rw',
                                                                        '/pilot/control': 'ro', '/pilot/replies': 'rw'}
                              and all('sim-replies' not in value and 'sim-control' not in value for value in pilot_binds)}
    report = {'checked_at': datetime.now(timezone.utc).isoformat(), 'collector_source_sha256': sha256_file(__file__),
              'jobs': jobs, 'trajectories': trajectories,
              'model_mount_checks': model_mounts,
              'gpu_after': subprocess.check_output(['nvidia-smi', '--query-gpu=index,uuid,memory.used,utilization.gpu',
                                                    '--format=csv,noheader'], text=True).strip(),
              'compute_processes_after': subprocess.check_output(['nvidia-smi', '--query-compute-apps=gpu_uuid,pid,used_memory',
                                                                  '--format=csv,noheader'], text=True).strip()}
    publish(args.output, report)
    print(json.dumps({'jobs': len(jobs), 'trajectories': len(trajectories),
                      'command_contract_checks_pass': all(all(x['checks'].values()) for x in trajectories.values()),
                      'model_mount_checks_pass': all(x['only_legal_exchange_mounted'] for x in model_mounts.values())}))


if __name__ == '__main__':
    main()
