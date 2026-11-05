"""Finish only the three remaining frozen DGX blocks after terminal audits."""
import argparse
from datetime import datetime, timezone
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
from wmd.comparison_execution import audit_block, export_block, read
from wmd.jobs import launch
from wmd.pilot_exchange import label, publish

CODE = ['scripts/run_comparison_bank.py', 'scripts/run_dgx_pilot.py', 'scripts/dgx_run.py',
        'diagnostics/comparison_bank_2026-11-05/worker.py', 'src/wmd/comparison.py',
        'src/wmd/pilot_exchange.py', 'src/wmd/pilot_snapshot.py', 'src/wmd/pilot_rules.py',
        'src/wmd/adapters/cosmos.py', 'src/wmd/adapters/robocasa.py']


def frozen_code():
    hashes = {}
    for relative in CODE:
        original = subprocess.check_output(['git', 'show', f'00f2efd:{relative}'], cwd=ROOT)
        if original != (ROOT / relative).read_bytes():
            raise ValueError(f'Active experiment code changed: {relative}')
        hashes[relative] = sha256_file(ROOT / relative)
    return hashes


def idle_pair():
    output = subprocess.check_output(['nvidia-smi', '--query-gpu=index,uuid,memory.used,utilization.gpu',
                                      '--format=csv,noheader,nounits'], text=True, timeout=10)
    apps = subprocess.check_output(['nvidia-smi', '--query-compute-apps=gpu_uuid,pid', '--format=csv,noheader'],
                                   text=True, timeout=10)
    exclusions = read(ROOT / 'configs/dgx-exclusions.json')['excluded_gpu_uuids']
    selected = []
    for line in output.splitlines():
        index, uuid, memory, utilization = [v.strip() for v in line.split(',')]
        if int(index) in (1, 2):
            if uuid in exclusions or uuid in apps or int(memory) > 512 or int(utilization) != 0:
                raise RuntimeError('Declared DGX pair is not idle; no additional block launched')
            selected.append(line)
    if len(selected) != 2:
        raise RuntimeError('Incomplete GPU inventory')
    return selected


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Continuation interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--execution-id', default='execution-01')
    args = p.parse_args()
    if ROOT != Path('/raid/users_data/nsassy/World-Model-Decisions') or os.getuid() != 1005:
        raise RuntimeError('Declared DGX RAID account required')
    execution = ROOT / 'outputs/comparison_bank_2026-11-05' / label(args.execution_id)
    execution.mkdir(parents=True, exist_ok=False)
    cpus = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0, cpus[:4])
    start = time.monotonic()
    protocol_sha = sha256_file(ROOT / 'configs/comparison-bank-2026-11-05.json')
    publish(execution / 'execution.json', {'scope': 'execute only the remaining declared comparison blocks',
                                          'protocol_sha256': protocol_sha, 'frozen_experiment_code': frozen_code(),
                                          'blocks': [0, 1, 2, 3], 'remaining_gpu_blocks': [1, 2, 3],
                                          'first_existing_job': 'comparison-b0-20261105-01',
                                          'timeout_seconds': 45000, 'retry_or_replacement_allocated': False})
    report = {'status': 'running', 'exports': [], 'review_scores_pending': True, 'milestone_complete': False}
    events = (execution / 'events.jsonl').open('x')

    def event(value):
        value['at_utc'] = datetime.now(timezone.utc).isoformat()
        events.write(json.dumps(value) + '\n')
        events.flush()
        print(json.dumps(value), flush=True)

    try:
        first = ROOT / 'outputs/jobs/comparison-b0-20261105-01'
        first_spec = read(first / 'job.json')
        deadline = datetime.fromisoformat(first_spec['created_at']).timestamp() + first_spec['timeout_seconds'] + 60
        event({'event': 'waiting_for_existing_block0'})
        while not (first / 'result.json').is_file():
            if datetime.now(timezone.utc).timestamp() > deadline or time.monotonic() - start > 45000:
                raise TimeoutError('Existing first block has no terminal record inside its declared bound')
            time.sleep(20)
        for block in range(4):
            if sha256_file(ROOT / 'configs/comparison-bank-2026-11-05.json') != protocol_sha:
                raise ValueError('Frozen protocol changed during execution')
            frozen_code()
            run_id = f'b{block}-01'
            job_id = f'comparison-b{block}-20261105-01'
            if block:
                if time.monotonic() - start + 10800 > 45000:
                    raise TimeoutError('Insufficient remaining continuation budget for a whole block')
                health = idle_pair()
                event({'event': 'starting_declared_block', 'block': block, 'idle_pair': health})
                _, result = launch(ROOT / 'outputs/jobs', job_id,
                                   [sys.executable, '-B', str(ROOT / 'scripts/run_comparison_bank.py'), '--block', str(block), '--run-id', run_id],
                                   10800, ROOT, ROOT / 'scripts/run_job.py')
                if result['state'] != 'succeeded':
                    raise RuntimeError(f'Block{block} stopped: {result["state"]}; preserve it without retry')
            event({'event': 'auditing_terminal_block', 'block': block})
            summary, run, files, physics = audit_block(ROOT, run_id, block, job_id)
            manifest = export_block(execution / 'exports', summary, run, files, physics)
            report['exports'].append(manifest)
            event({'event': 'block_audited_and_exported', 'block': block,
                   'branches': len(summary['branches']), 'unknowns': summary['invalid_or_unknown_retained']})
        report['status'] = 'completed_collection'
    except (Exception, KeyboardInterrupt) as exc:
        report.update(status='stopped', error=repr(exc))
        raise
    finally:
        report['seconds'] = time.monotonic() - start
        publish(execution / 'result.json', report)
        events.close()


if __name__ == '__main__':
    main()
