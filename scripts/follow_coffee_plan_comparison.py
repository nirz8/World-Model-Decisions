"""Bounded read-only follow-up: audit, transfer and independently check completed48-branch mug comparison."""
import argparse
import json
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import label, publish
from wmd.coffee_plan_evidence import audit_arrays
from watch_comparison_outputs import extract

REMOTE = '/raid/users_data/nsassy/World-Model-Decisions'


def ssh(code):
    return subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', 'lab-dgx',
                           shlex.join(['python3', '-B', '-c', code])], timeout=60, check=True, capture_output=True, text=True)


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Follower interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-id', default='grasp-01')
    p.add_argument('--coordinator-job', default='coffee-plans-20261109-01')
    a = p.parse_args()
    run_id, job = label(a.run_id), label(a.coordinator_job)
    output = ROOT / 'outputs/coffee_plan_followup_2026-11-09' / run_id
    output.mkdir(parents=True, exist_ok=False)
    mirror = output / 'mirror'
    mirror.mkdir()
    report = {'status': 'waiting', 'remote_run': run_id}
    start = time.monotonic()
    events = (output / 'events.jsonl').open('x')
    status_code = ("import json;from pathlib import Path;r=Path(" + repr(REMOTE) + ");"
                   "p=r/'outputs/jobs'/" + repr(job) + "/'result.json';"
                   "print(p.read_text() if p.is_file() else json.dumps({'state':'running'}))")
    try:
        while time.monotonic() - start < 27600:
            try:
                state = json.loads(ssh(status_code).stdout)
            except (OSError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
                if isinstance(exc, subprocess.CalledProcessError) and exc.returncode != 255:
                    raise
                events.write(json.dumps({'connection_error': str(exc)}) + '\n')
                events.flush()
                time.sleep(20)
                continue
            if state['state'] != 'running':
                publish(output / 'coordinator-terminal.json', state)
                if state['state'] != 'succeeded':
                    raise RuntimeError('Qualification stopped; do not relaunch or replace trials')
                export_job = 'coffee-plan-export-20261109-01'
                launch_code = ("import json,subprocess;from pathlib import Path;r=Path("+repr(REMOTE)+");"
                    "j=r/'outputs/jobs'/"+repr(export_job)+";"
                    "print(json.dumps({'already_present':True})) if j.exists() else "
                    "subprocess.run(['python3','-B','scripts/run_job.py','--job-id',"+repr(export_job)+
                    ",'--timeout-seconds','1200','--detach','--','python3','-B','scripts/export_coffee_plans.py','--run-id',"+
                    repr(run_id)+",'--coordinator-job',"+repr(job)+"],cwd=r,check=True)")
                ssh(launch_code)
                export_status_code = ("import json;from pathlib import Path;r=Path("+repr(REMOTE)+");"
                    "p=r/'outputs/jobs'/"+repr(export_job)+"/'result.json';"
                    "print(p.read_text() if p.is_file() else json.dumps({'state':'running'}))")
                export_start=time.monotonic()
                while True:
                    export_state=json.loads(ssh(export_status_code).stdout)
                    if export_state['state']!='running':
                        if export_state['state']!='succeeded':raise RuntimeError('Read-only export failed; collection is not relaunched')
                        break
                    if time.monotonic()-export_start>1260:raise TimeoutError('Export deadline')
                    time.sleep(20)
                meta_code=("from pathlib import Path;print((Path("+repr(REMOTE)+")/'outputs/coffee_plan_comparison_2026-11-09'/"+
                           repr(run_id)+"/'exports/manifest.json').read_text())")
                meta = json.loads(ssh(meta_code).stdout)
                if (meta['run_id'] != run_id or not meta['audited'] or
                        meta['archive'] != f'{REMOTE}/outputs/coffee_plan_comparison_2026-11-09/{run_id}/exports/evidence.tar.gz' or
                        not 0 < meta['bytes'] < 1073741824 or
                        meta['protocol_sha256'] != sha256_file(ROOT / 'configs/coffee-plan-comparison-2026-11-09.json')):
                    raise ValueError('Export identity/size/protocol mismatch')
                archive = output / 'evidence.tar.gz'
                with archive.open('xb') as stream:
                    subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', 'lab-dgx',
                                    shlex.join(['cat', meta['archive']])], stdout=stream, stderr=subprocess.PIPE,
                                   timeout=60, check=True)
                if archive.stat().st_size != meta['bytes'] or sha256_file(archive) != meta['sha256']:
                    raise ValueError('Transfer integrity mismatch')
                extract(archive, mirror, run_id)
                publish(output / 'export.json', meta)
                analysis = audit_arrays(mirror, run_id)
                publish(output / 'analysis.json', analysis)
                from wmd.coffee_plan_review import build
                review=build(mirror,run_id,output/'review')
                publish(output/'review-pack.json',review)
                report['status'] = 'completed_audit_and_analysis'
                print(json.dumps({'status': report['status'], 'analysis': str(output / 'analysis.json')}), flush=True)
                return
            time.sleep(20)
        raise TimeoutError('Finite follower deadline reached')
    except (Exception, KeyboardInterrupt) as exc:
        report.update(status='stopped', error=repr(exc))
        raise
    finally:
        report['seconds'] = time.monotonic() - start
        publish(output / 'result.json', report)
        events.close()


if __name__ == '__main__':
    main()
