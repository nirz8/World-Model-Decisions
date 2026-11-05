"""Prepare or run a bounded, separately configured visual-judge adapter on one review pack.

The trusted adapter reads one legal JSON request on stdin and writes one strict
score/abstain/reason JSON object on stdout. Configure credentials in its environment,
never in command arguments. This wrapper does not select/download a model or allocate GPUs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.jobs import stop_group
from wmd.pilot_exchange import label, publish
from wmd.visual_judge import answer, public_pack, request, RUBRIC


def invoke(command, payload, timeout):
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        stdout, stderr = proc.communicate(json.dumps(payload), timeout=timeout)
    except BaseException:
        stop_group(proc)
        raise
    return proc.returncode, stdout, stderr


def main():
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f'Visual judge interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--review-html', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--judge-id', required=True)
    p.add_argument('--model-id', required=True)
    p.add_argument('--parameters', type=Path, help='Credential-free frozen decoding parameters as JSON')
    p.add_argument('--timeout-seconds', type=int, default=45, choices=range(1, 121))
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare-only', action='store_true')
    mode.add_argument('--adapter', nargs=argparse.REMAINDER)
    args = p.parse_args()
    judge_id = 'automated-' + label(args.judge_id)
    if not args.model_id.strip() or len(args.model_id) > 256 or args.adapter == []:
        p.error('An explicit model identifier and nonempty adapter command are required')
    parameters = json.loads(args.parameters.read_text()) if args.parameters else {}
    allowed_parameters = {'temperature', 'top_p', 'seed', 'max_tokens', 'max_output_tokens',
                          'min_tokens', 'detail', 'reasoning_effort', 'repetition_penalty'}
    if not isinstance(parameters, dict) or not set(parameters).issubset(allowed_parameters):
        p.error('Use credential-free decoding parameters; keep credentials in the environment')
    cards, pack_hash = public_pack(args.review_html.read_text())
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    responses = {}
    start = time.monotonic()
    report = {'status': 'preparing' if args.prepare_only else 'running', 'configured_model_id': args.model_id,
              'judge_id': judge_id, 'pack_sha256': pack_hash, 'items': len(cards), 'completed_items': 0,
              'source_or_outcome_metadata_provided': False, 'adapter_executed': False,
              'model_execution_independently_verified': False}
    publish(output / 'judge.json', {**report, 'parameters': parameters, 'timeout_per_item_seconds': args.timeout_seconds,
                                   'rubric_sha256': hashlib.sha256(RUBRIC.encode()).hexdigest(),
                                   'adapter_command_sha256': hashlib.sha256(json.dumps(args.adapter).encode()).hexdigest()})
    try:
        for card in cards:
            identity = label(card['id'])
            payload = request(card, pack_hash, judge_id, args.model_id, parameters)
            publish(output / 'requests' / f'{identity}.json', payload)
            if args.prepare_only:
                continue
            if time.monotonic() - start > 96 * args.timeout_seconds + 60:
                raise TimeoutError('Whole-judge execution cap exceeded')
            code, stdout, stderr = invoke(args.adapter, payload, args.timeout_seconds)
            publish(output / 'responses' / f'{identity}-execution.json',
                    {'exit_code': code, 'stdout': stdout, 'stderr_sha256': hashlib.sha256(stderr.encode()).hexdigest()})
            if code:
                raise RuntimeError(f'Judge adapter exited{code}; no retry or substituted score')
            response = answer(json.loads(stdout))
            publish(output / 'responses' / f'{identity}.json', response)
            responses[identity] = response
            report['completed_items'] += 1
            report['adapter_executed'] = True
        report['status'] = 'prepared_requests_only' if args.prepare_only else 'completed'
        if not args.prepare_only:
            publish(output / 'future-judgments.json', {'schema_version': 'wmd.visual-review.v1',
                                                      'pack_sha256': pack_hash, 'judge_id': judge_id, 'answers': responses})
    except (Exception, KeyboardInterrupt) as exc:
        report.update(status='stopped', error=repr(exc))
        raise
    finally:
        report['seconds'] = time.monotonic() - start
        publish(output / 'result.json', report)


if __name__ == '__main__':
    main()
