"""Bounded read-only DGX export follower; prepare local analysis/review artifacts."""
import argparse
import json
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import tarfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import label, publish
from analyze_comparison_bank import analyze
from build_comparison_review import build
from wmd.candidate_bundle import read_candidate

REMOTE = '/raid/users_data/nsassy/World-Model-Decisions/outputs/comparison_bank_2026-11-05'


def ssh(argv, **kwargs):
    return subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', 'lab-dgx', shlex.join(argv)],
                          check=True, timeout=30, **kwargs)


def extract(archive, destination, run_id):
    with tarfile.open(archive) as tar:
        members = tar.getmembers()
        for member in members:
            name = Path(member.name)
            target = destination / name
            if (name.is_absolute() or '..' in name.parts or not name.parts or
                    name.parts[0] not in {run_id, 'artifacts', 'audits'} or not member.isfile() or
                    not target.resolve().is_relative_to(destination.resolve()) or target.exists()):
                raise ValueError('Unsafe or duplicate archive member')
        for member in members:
            target = destination / member.name
            target.parent.mkdir(parents=True, exist_ok=True)
            source = tar.extractfile(member)
            if source is None:
                raise ValueError('Missing archive payload')
            with target.open('xb') as output:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)


def index(directory, ready):
    rows = ''.join(f'<li>Block {b + 1}: ' +
                   (f'<a href="block{b}/review.html">Review future pictures</a>' if b in ready else 'Waiting for collection and checks') +
                   '</li>' for b in range(4))
    page = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Future reviews</title>'
            '<style>body{font:18px system-ui;max-width:800px;margin:60px auto;padding:20px;line-height:1.7}</style>'
            '<h1>Future-picture reviews</h1><p>Use the same judgment rule for every item. '
            'Final outcomes and model scores are hidden. Download each completed review before closing it.</p>'
            '<ul>' + rows + '</ul><p>This page updates as checked blocks arrive. Reload to see newly available reviews.</p></html>')
    temporary = directory / 'index.html.pending'
    temporary.write_text(page)
    temporary.replace(directory / 'index.html')


def check_frozen_actions(run, audit):
    import numpy as np
    result = json.loads((run / 'result.json').read_text())
    checked = 0
    for row in audit['branches']:
        if not row['valid_start']:
            continue
        proposal = result['origins'][str(row['origin'])]['proposals'][str(row['candidate_seed'])]
        arrays, _ = read_candidate(run / 'candidates' / proposal['candidate'], proposal['manifest']['input_digest'])
        prefix = np.asarray(row['actual_first_prefix'])
        if prefix.shape != (min(32, row['actions']), 7) or not np.array_equal(prefix, arrays['actions'][:len(prefix)]):
            raise ValueError('Actual first commands differ from the frozen proposal')
        checked += 1
    return checked


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Export follower interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--execution-id', default='execution-01')
    p.add_argument('--local-id', default='collection-01')
    args = p.parse_args()
    execution_id, local_id = label(args.execution_id), label(args.local_id)
    output = ROOT / 'outputs/comparison_followup_2026-11-05' / local_id
    output.mkdir(parents=True, exist_ok=False)
    mirror = output / 'mirror'
    mirror.mkdir()
    reviews = ROOT / 'outputs/comparison_review_2026-11-05' / local_id
    reviews.mkdir(parents=True, exist_ok=False)
    index(reviews, [])
    received, runs, transfer_attempts = [], [], {}
    report = {'status': 'waiting_for_exports', 'review_index': str(reviews / 'index.html'),
              'blocks_analyzed': [], 'review_judgments_pending': True, 'milestone_complete': False}
    events = (output / 'events.jsonl').open('x')
    start = time.monotonic()
    query = ("import json;from pathlib import Path; p=Path(" + repr(f'{REMOTE}/{execution_id}') + ");"
             "exports=[json.loads(f.read_text()) for f in sorted((p/'exports').glob('block[0-3].json'))];"
             "result=json.loads((p/'result.json').read_text()) if (p/'result.json').is_file() else None;"
             "print(json.dumps({'exports':exports,'result':result}))")
    try:
        while time.monotonic() - start < 45000:
            try:
                state = json.loads(ssh(['python3', '-c', query], capture_output=True, text=True).stdout)
            except (subprocess.SubprocessError, OSError, json.JSONDecodeError) as exc:
                events.write(json.dumps({'read_connection_error': str(exc)}) + '\n')
                events.flush()
                time.sleep(30)
                continue
            for meta in state['exports']:
                block = meta['block']
                if block in received:
                    continue
                if (type(block) is not int or block not in range(4) or meta['run_id'] != f'b{block}-01' or
                        meta['archive'] != f'{REMOTE}/{execution_id}/exports/block{block}.tar.gz' or
                        not meta['audited'] or not 0 < meta['bytes'] < 100000000 or
                        meta['protocol_sha256'] != sha256_file(ROOT / 'configs/comparison-bank-2026-11-05.json')):
                    raise ValueError('Remote export does not match the declared plan')
                attempt = transfer_attempts.get(block, 0) + 1
                transfer_attempts[block] = attempt
                archive = output / f'block{block}-transfer{attempt}.tar.gz'
                try:
                    with archive.open('xb') as stream:
                        ssh(['cat', meta['archive']], stdout=stream, stderr=subprocess.PIPE)
                except (subprocess.SubprocessError, OSError):
                    if attempt >= 3:
                        raise
                    continue
                if archive.stat().st_size != meta['bytes'] or sha256_file(archive) != meta['sha256']:
                    raise ValueError('Export archive integrity check failed')
                extract(archive, mirror, meta['run_id'])
                run = mirror / meta['run_id']
                audit = json.loads((mirror / f'audits/block{block}.json').read_text())
                checked_prefixes = check_frozen_actions(run, audit)
                review = build(run, reviews / f'block{block}')
                runs.append(run)
                analysis = analyze(runs, artifacts=mirror / 'artifacts')
                publish(output / f'analysis-after-block{block}.json', analysis)
                publish(output / f'imported-block{block}.json', {'export': meta, 'review': review,
                                                               'actual_frozen_prefixes_checked': checked_prefixes})
                received.append(block)
                report['blocks_analyzed'] = received[:]
                report['status'] = 'partial_collection_analyzed'
                index(reviews, received)
                events.write(json.dumps({'block_ready': block, 'review_items': review['items']}) + '\n')
                events.flush()
                print(json.dumps({'block_ready': block, 'review': review['review']}), flush=True)
            if state['result'] is not None:
                report['remote_result'] = state['result']
                if state['result']['status'] != 'completed_collection':
                    raise RuntimeError('DGX continuation stopped; preserve partial exports and inspect the recorded error')
                if set(received) == set(range(4)):
                    report['status'] = 'collection_analyzed_visual_review_pending'
                    return
            time.sleep(30)
        raise TimeoutError('Bounded export/analysis follow-up timed out')
    except (Exception, KeyboardInterrupt) as exc:
        report.update(status='stopped', error=repr(exc))
        raise
    finally:
        report['seconds'] = time.monotonic() - start
        publish(output / 'result.json', report)
        events.close()


if __name__ == '__main__':
    main()
