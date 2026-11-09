"""Read-only audits for the24-branch execution control (stdlib on DGX)."""
import json
from pathlib import Path
import tarfile

from .assets import sha256_file
from .comparison import admit_start
from .comparison_execution import bundle
from .contact_decisions import require_boundary, validate_prefix, validate_trace
from .replanning import ARMS, summarize, validate_fragment
from .pilot_exchange import label, publish


def read(path):
    return json.loads(Path(path).read_text())


def audit(root, run_id, coordinator_job, arrays=False):
    run_id, coordinator_job = label(run_id), label(coordinator_job)
    run = root / 'outputs/replanning_control_2026-11-09' / run_id
    artifacts = root / 'outputs/dgx_limits_2026-11-04'
    spec, result = read(run / 'run.json'), read(run / 'result.json')
    protocol = spec['protocol']
    if (read(root / 'outputs/jobs' / coordinator_job / 'result.json')['state'] != 'succeeded' or
            result['status'] != 'completed' or result.get('cleanup_errors') or len(result['model_calls']) > 384):
        raise ValueError('Coordinator did not finish cleanly within the query cap')
    expected = {(o, a, s) for o in [206, 207, 208, 209] for a in ARMS for s in [195, 196, 197]}
    addresses = [(r['origin'], r['arm'], r['continuation_seed']) for r in result['branches']]
    if len(addresses) != 24 or set(addresses) != expected:
        raise ValueError('Missing, duplicate or substituted slot')
    if any(sha256_file(root / f) != h for f, h in spec['frozen_files'].items()):
        raise ValueError('Frozen execution/input file changed')
    calls = {c['candidate']: c for c in result['model_calls']}
    if len(calls) != len(result['model_calls']):
        raise ValueError('Duplicate model call identity')
    used = set()
    jobs = set()
    rows = []
    total_array_commands = 0

    def job(name):
        if read(root / 'outputs/jobs' / name / 'result.json')['state'] != 'succeeded':
            raise ValueError(f'Worker not cleanly terminal: {name}')
        jobs.add(name)

    def state(base):
        return read(base / 'initial-private-state.json'), read(base / 'initial-physics.json')

    def observation(name, origin, boundary):
        m = bundle(run / 'observations' / name, 'wmd.observation.v1')
        require_boundary(m, origin, boundary)
        return m

    for row in result['branches']:
        origin, arm, stream, repeat = [row[k] for k in ['origin', 'arm', 'continuation_seed', 'repeat']]
        session = f'e{origin}-{arm}-r{repeat}'
        phase = f'e{origin}-r{repeat}'
        job(f'rp-{run_id}-{phase}-model')
        job(row['sim_job'])
        base = artifacts / row['sim_job']
        ready = read(run / phase / 'sim-replies' / session / 'ready.json')
        source = result['origins'][str(origin)]
        fragment = read(run / 'fragments' / f'origin{origin}-{arm}.json')
        cached = bundle(run / 'candidates' / fragment['candidate'], 'wmd.candidate.v1')
        validate_fragment(fragment, origin, cached)
        if source['fragments'][arm] != fragment:
            raise ValueError('Fragment differs from frozen source record')
        source_obs = observation(fragment['source_observation'], origin, fragment['source_action_index'])
        if cached['input_digest'] != source_obs['digest']:
            raise ValueError('Cached source/input mismatch')
        reset = admit_start(*state(run / 'references' / f'origin{origin}'), *state(base),
                            ready['initial_image_comparison'], protocol)
        decision = {'development_admitted': False, 'reason': 'decision boundary unavailable'}
        if ready['total_actions'] == 240 and not ready['initial_success']:
            decision = admit_start(*state(run / 'references' / f'origin{origin}' / 'decision'),
                                   *state(base / 'decision'), ready['image_comparison'], protocol)
        valid = reset['development_admitted'] and decision['development_admitted']
        if reset != row['reset_check'] or decision != row['decision_check'] or valid != row['valid_start']:
            raise ValueError('Private reconstruction admission mismatch')
        episode = read(base / 'episode.json')
        steps = [json.loads(line) for line in (base / 'steps.jsonl').read_text().splitlines()]
        prefix = validate_prefix(read(run / 'prefixes' / f'origin{origin}.json'), origin)
        trace = validate_trace(steps, prefix, episode['completed'], episode['success'], state(base)[1]['time'])
        if (len(steps) != row['actions'] or len(steps) != episode['actions_executed'] or
                (valid and (episode['success'] != row['success'] or episode['completed'] != row['completed'])) or
                (not valid and (row['success'] is not None or row['completed'] or episode['chunks']))):
            raise ValueError('Episode/outcome/count mismatch')
        count = min(240, len(steps))
        current = observation(ready['observation'], origin, count)
        commands = 0
        for i, chunk in enumerate(episode['chunks']):
            name = chunk['candidate']
            manifest = bundle(run / 'candidates' / name, 'wmd.candidate.v1')
            offset = fragment['offset'] if i == 0 else 0
            requested = 16 if i == 0 else min(16, 500 - count)
            if i == 0:
                if name != fragment['candidate'] or manifest != cached or count != 240 or chunk != row['fragment_receipt']:
                    raise ValueError('First fragment differs from declared cached choice')
            else:
                call = calls[name]
                if (call['manifest'] != manifest or manifest['input_digest'] != current['digest'] or
                        manifest['seed'] != stream or call['session'] != session or call['phase'] != phase or
                        call['observation'] != current_name):
                    raise ValueError('Continuation is not the current-input policy/stream')
                used.add(name)
            executed = chunk['steps_executed']
            if (chunk['candidate_digest'] != manifest['digest'] or chunk['candidate_offset'] != offset or
                    chunk['requested_steps'] != requested or not 0 < executed <= requested or
                    (executed < requested and not chunk['success']) or chunk['steps'] != steps[count:count + executed]):
                raise ValueError('Receipt/source/actual-command mismatch')
            expected_kind = 'cached_fragment' if i == 0 else 'continuation'
            if any(s['command_kind'] != expected_kind for s in chunk['steps']):
                raise ValueError('Incorrect command provenance')
            if arrays:
                from .candidate_bundle import read_candidate
                data, _ = read_candidate(run / 'candidates' / name, manifest['input_digest'])
                actual = [s['actual_action'][:7] for s in chunk['steps']]
                if data['actions'][offset:offset + executed].tolist() != actual:
                    raise ValueError('Executed commands differ from immutable candidate array')
                commands += executed
            count += executed
            current_name = chunk['observation']
            current = observation(current_name, origin, count)
            if chunk['total_actions'] != count or (chunk['terminal'] and count != len(steps)):
                raise ValueError('Current timestamp or first-success stopping mismatch')
        if count != len(steps) or (valid and not episode['chunks']):
            raise ValueError('Trace lacks a complete receipt inventory')
        task = [json.loads(line) for line in (base / 'task-trace.jsonl').read_text().splitlines()]
        if len(task) != len(steps) or [t['episode_action_index'] for t in task] != list(range(1, len(steps) + 1)):
            raise ValueError('Incomplete task/contact trace')
        first = lambda key, value=True: next((t['episode_action_index'] for t in task if t[key] == value), None)
        rows.append({'origin': origin, 'arm': arm, 'continuation_seed': stream, 'valid_start': valid,
                     'success': row['success'], 'actions': len(steps), 'trace': trace,
                     'array_commands_checked': commands, 'first_stop_contact': first('stop_contact'),
                     'first_microwave_off': first('microwave_on', False), 'any_start_contact': first('start_contact') is not None,
                     'any_door_open': first('door_open') is not None})
        total_array_commands += commands
    if used != set(calls):
        raise ValueError('Unused or missing continuation model-call records')
    if result['summary'] != summarize(result['branches']):
        raise ValueError('Summary recomputation mismatch')
    return {'audited': True, 'arrays_independently_checked': arrays, 'array_commands_checked': total_array_commands,
            'source_commit': spec['source_commit'], 'run_id': run_id, 'worker_jobs_checked': len(jobs),
            'model_calls': len(calls), 'successful': sum(r['success'] is True for r in rows),
            'failed': sum(r['success'] is False for r in rows), 'unknown': sum(r['success'] is None for r in rows),
            'branches': rows, 'summary': result['summary']}


def export(root, run_id, coordinator_job):
    """Export legal bundles and small traces, leaving large private snapshots on DGX."""
    run_id = label(run_id)
    run = root / 'outputs/replanning_control_2026-11-09' / run_id
    destination = run / 'exports'
    if (destination / 'manifest.json').is_file():
        return read(destination / 'manifest.json')
    report = audit(root, run_id, coordinator_job)
    destination.mkdir(exist_ok=False)
    publish(destination / 'audit.json', report)
    result = read(run / 'result.json')
    files = [(run / name, f'{run_id}/{name}') for name in ['run.json', 'result.json', 'sources.json', 'events.jsonl']]
    for folder in ['observations', 'candidates', 'prefixes', 'fragments']:
        files.extend((p, f'{run_id}/{p.relative_to(run)}') for p in (run / folder).rglob('*') if p.is_file())
    for row in result['branches']:
        base = root / 'outputs/dgx_limits_2026-11-04' / row['sim_job']
        for name in ['episode.json', 'steps.jsonl', 'task-trace.jsonl', 'initial-physics.json']:
            files.append((base / name, f'artifacts/{row["sim_job"]}/{name}'))
    files.append((destination / 'audit.json', 'audits/replanning.json'))
    archive = destination / 'evidence.tar.gz'
    with archive.open('xb') as stream, tarfile.open(fileobj=stream, mode='w:gz') as tar:
        for path, relative in files:
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                raise ValueError('Unsafe evidence path')
            tar.add(path, arcname=relative, recursive=False)
    manifest = {'run_id': run_id, 'archive': str(archive), 'bytes': archive.stat().st_size,
                'sha256': sha256_file(archive), 'protocol_sha256': read(run / 'run.json')['protocol_sha256'], 'audited': True}
    publish(destination / 'manifest.json', manifest)
    return manifest


def audit_arrays(mirror, run_id):
    """Independent local verification against original32-row arrays and source inputs."""
    from .candidate_bundle import read_candidate
    run = mirror / label(run_id)
    result = read(run / 'result.json')
    remote = read(mirror / 'audits/replanning.json')
    if not remote['audited'] or result['status'] != 'completed' or remote['summary'] != summarize(result['branches']):
        raise ValueError('Mirrored audit/result mismatch')
    calls = {c['candidate']: c for c in result['model_calls']}
    commands = 0
    rows = []
    for row in result['branches']:
        origin, arm = row['origin'], row['arm']
        base = mirror / 'artifacts' / row['sim_job']
        episode = read(base / 'episode.json')
        steps = [json.loads(line) for line in (base / 'steps.jsonl').read_text().splitlines()]
        prefix = validate_prefix(read(run / 'prefixes' / f'origin{origin}.json'), origin)
        validate_trace(steps, prefix, episode['completed'], episode['success'], read(base / 'initial-physics.json')['time'])
        fragment = read(run / 'fragments' / f'origin{origin}-{arm}.json')
        count = 240
        checked = 0
        for i, chunk in enumerate(episode['chunks']):
            name = chunk['candidate']
            m = read(run / 'candidates' / name / 'manifest.json')
            arrays, m = read_candidate(run / 'candidates' / name, m['input_digest'])
            if i == 0:
                validate_fragment(fragment, origin, m)
                source = bundle(run / 'observations' / fragment['source_observation'], 'wmd.observation.v1')
                require_boundary(source, origin, fragment['source_action_index'])
                offset = fragment['offset']
            else:
                call = calls[name]
                source = bundle(run / 'observations' / call['observation'], 'wmd.observation.v1')
                require_boundary(source, origin, count)
                if call['manifest'] != m or m['seed'] != row['continuation_seed']:
                    raise ValueError('Continuation source/seed mismatch')
                offset = 0
            n = chunk['steps_executed']
            if (source['digest'] != m['input_digest'] or chunk['candidate_offset'] != offset or
                    chunk['candidate_digest'] != m['digest'] or chunk['steps'] != steps[count:count+n] or
                    arrays['actions'][offset:offset+n].tolist() != [s['actual_action'][:7] for s in chunk['steps']]):
                raise ValueError('Array/source/actual command mismatch')
            count += n
            checked += n
        if row['valid_start'] and count != len(steps):
            raise ValueError('Incomplete array audit')
        rows.append({'origin': origin, 'arm': arm, 'continuation_seed': row['continuation_seed'],
                     'commands_checked': checked})
        commands += checked
    return {'independently_verified_arrays': True, 'commands_checked': commands, 'branches': rows,
            'remote_audit_sha256': sha256_file(mirror / 'audits/replanning.json'), 'summary': result['summary']}
