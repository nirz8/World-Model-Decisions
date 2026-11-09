"""Read-only task qualification audits, stdlib on DGX and arrays locally."""
import gzip
import hashlib
import json
from pathlib import Path
import tarfile

from .assets import sha256_file
from .coffee_qualification import CASES, require_protocol, require_observation, request_steps, summarize, validate_trace
from .comparison_execution import bundle
from .pilot_exchange import label, publish


def read(path):
    return json.loads(Path(path).read_text())


def lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def verify_episodes(run, artifacts, arrays=False):
    spec, result = read(run / 'run.json'), read(run / 'result.json')
    require_protocol(spec['protocol'])
    rows = result['episodes']
    if (result['status'] != 'completed' or result.get('cleanup_errors') or
            [(r['environment_seed'], r['layout'], r['style']) for r in rows] != CASES or
            result['summary'] != summarize(rows) or len(result['model_calls']) > 304):
        raise ValueError('Incomplete/substituted allocation or invalid summary')
    calls = {c['candidate']: c for c in result['model_calls']}
    if len(calls) != len(result['model_calls']):
        raise ValueError('Duplicate query identity')
    used, output = set(), []
    for row in rows:
        seed, layout, style = [row[k] for k in ['environment_seed', 'layout', 'style']]
        base = artifacts / label(row['sim_job'])
        episode = read(base / 'episode.json')
        steps, task = lines(base / 'steps.jsonl'), lines(base / 'task-trace.jsonl')
        trace = validate_trace(steps, task, episode['completed'], episode['success'], episode['initial_time'], episode['initial_step'])
        if (row['status'] != 'finished' or not row['completed'] or row['success'] != episode['success'] or
                row['actions'] != len(steps) or episode['actions_executed'] != len(steps) or row['trace_audit'] != trace or
                (episode['environment_seed'], episode['layout'], episode['style']) != (seed, layout, style) or
                len(episode['chunks']) != row['model_queries'] or not 0 < row['model_queries'] <= 38 or
                len(episode['references']) != len(episode['chunks']) + 1):
            raise ValueError('Episode/slot/outcome inventory mismatch')
        count, commands, legal = 0, 0, 0
        for chunk in episode['chunks']:
            name = label(chunk['candidate'])
            call = calls[name]
            m = bundle(run / 'candidates' / name, 'wmd.candidate.v1')
            obs = bundle(run / 'observations' / label(call['observation']), 'wmd.observation.v1')
            require_observation(obs, seed, layout, style, count)
            if (call['phase'] != f'e{seed}' or call['manifest'] != m or m['seed'] != 195 or
                    m['input_digest'] != obs['digest'] or name in used or chunk['candidate_digest'] != m['digest'] or
                    chunk['requested_steps'] != request_steps(count)):
                raise ValueError('Query not conditioned on current task input')
            n = chunk['steps_executed']
            if (not 0 < n <= chunk['requested_steps'] or (n < chunk['requested_steps'] and not chunk['success']) or
                    chunk['steps'] != steps[count:count+n] or chunk['total_actions'] != count + n or
                    chunk['success'] != steps[count+n-1]['success'] or
                    chunk['terminal'] != (chunk['success'] or count+n == 600) or
                    (chunk['terminal'] and count+n != len(steps))):
                raise ValueError('Receipt/trace/stopping mismatch')
            if arrays:
                from .candidate_bundle import read_candidate
                from .observation_bundle import read_bundle
                data, _ = read_candidate(run / 'candidates' / name, obs['digest'])
                if data['actions'][:n].tolist() != [s['actual_action'][:7] for s in chunk['steps']]:
                    raise ValueError('Executed actions differ from source arrays')
                legal_obs, _ = read_bundle(run / 'observations' / call['observation'])
                ref = episode['references'][legal]
                if any(hashlib.sha256(v.tobytes(order='C')).hexdigest() != ref['legal_hashes'][k] for k, v in legal_obs.items()):
                    raise ValueError('Saved legal input differs from source-inventoried state')
                commands += n
            used.add(name)
            count += n
            final = bundle(run / 'observations' / chunk['observation'], 'wmd.observation.v1')
            require_observation(final, seed, layout, style, count)
            if final != chunk['observation_manifest'] or episode['references'][legal+1] != chunk['reference']:
                raise ValueError('Boundary reference/receipt mismatch')
            legal += 1
        if count != len(steps):
            raise ValueError('Incomplete action provenance')
        if arrays:
            obs, _ = read_bundle(run / 'observations' / episode['chunks'][-1]['observation'])
            if any(hashlib.sha256(v.tobytes(order='C')).hexdigest() != episode['references'][-1]['legal_hashes'][k] for k, v in obs.items()):
                raise ValueError('Terminal legal observation/state mismatch')
        expected_bounds = [0] + [c['total_actions'] for c in episode['chunks']]
        if [r['episode_action_index'] for r in episode['references']] != expected_bounds:
            raise ValueError('Missing reference boundary')
        first = lambda key: next((t['episode_action_index'] for t in task if t[key]), None)
        peak_height = max(t['object_position'][2] for t in task) - task[0]['object_position'][2]
        output.append({'environment_seed': seed, 'layout': layout, 'style': style, 'success': row['success'],
                       'actions': len(steps), 'queries': row['model_queries'], 'array_commands_checked': commands,
                       'legal_boundaries_checked': legal + 1 if arrays else 0,
                       'first_both_finger_contact_proxy': first('both_finger_contact_proxy'),
                       'first_coffee_machine_contact': first('coffee_machine_contact'),
                       'first_within_placement_tolerance': next((t['episode_action_index'] for t in task
                           if t['target_xy_distance'] < .04 and t['target_abs_z_distance'] < .10), None),
                       'peak_object_height_above_initial_m': peak_height,
                       'final_target_xy_distance_m': task[-1]['target_xy_distance'],
                       'final_target_abs_z_distance_m': task[-1]['target_abs_z_distance'],
                       'final_gripper_object_distance_m': task[-1]['gripper_object_distance'],
                       'reference_boundaries': len(episode['references'])})
    if used != set(calls):
        raise ValueError('Missing or unused model query')
    return {'audited': True, 'arrays_independently_checked': arrays, 'episodes': output,
            'source_commit': spec['source_commit'], 'summary': result['summary'], 'model_calls': len(calls),
            'array_commands_checked': sum(r['array_commands_checked'] for r in output),
            'legal_boundaries_checked': sum(r['legal_boundaries_checked'] for r in output),
            'nominal32_actual_under_replanning16_is_matched': False}


def audit(root, run_id, coordinator_job):
    run = root / 'outputs/coffee_qualification_2026-11-09' / label(run_id)
    spec, result = read(run / 'run.json'), read(run / 'result.json')
    if (read(root / 'outputs/jobs' / label(coordinator_job) / 'result.json')['state'] != 'succeeded' or
            any(sha256_file(root / f) != h for f, h in spec['frozen_files'].items()) or
            sha256_file(root / 'configs/coffee-qualification-2026-11-09.json') != spec['protocol_sha256']):
        raise ValueError('Source/protocol/terminal audit failed')
    report = verify_episodes(run, root / 'outputs/dgx_limits_2026-11-04')
    jobs, reference_bytes, states = set(), 0, 0
    for row in result['episodes']:
        phase = f'e{row["environment_seed"]}'
        for role, name in [('sim', row['sim_job']), ('model', row['model_job'])]:
            if (read(root / 'outputs/jobs' / name / 'result.json')['state'] != 'succeeded' or
                    read(root / 'outputs/dgx_limits_2026-11-04' / name / 'provenance.json')['source_commit'] != spec['source_commit']):
                raise ValueError('Worker failed or used different source')
            jobs.add(name)
        base = root / 'outputs/dgx_limits_2026-11-04' / row['sim_job']
        episode = read(base / 'episode.json')
        files = [episode['scene']] + [f for ref in episode['references'] for f in ref['files']]
        size = 0
        for f in files:
            path = base / f['file']
            if (not path.resolve().is_relative_to(base.resolve()) or path.is_symlink() or
                    path.stat().st_size != f['bytes'] or sha256_file(path) != f['sha256']):
                raise ValueError('Reference-state content identity failed')
            if 'uncompressed_sha256' in f:
                h, length = hashlib.sha256(), 0
                with gzip.open(path, 'rb') as stream:
                    for block in iter(lambda: stream.read(1024*1024), b''):
                        h.update(block); length += len(block)
                if h.hexdigest() != f['uncompressed_sha256'] or length != f['uncompressed_bytes']:
                    raise ValueError('Compressed reference round-trip failed')
            if f != episode['scene']:
                size += f['bytes']
        if size != episode['reference_storage_bytes'] or size != row['reference_storage_bytes'] or size > 12884901888 // 8:
            raise ValueError('Storage cap/inventory mismatch')
        reference_bytes += size
        states += len(episode['references'])
        ready = read(run / phase / 'sim-replies' / phase / 'ready.json')
        if ready['reference'] != episode['references'][0] or ready['total_actions'] != 0 or ready['success']:
            raise ValueError('Initial ready/reference mismatch')
        stop = read(run / phase / 'model-replies' / f'{row["model_queries"]+1:06d}.json')
        if stop != {'status': 'stopped', 'queries': row['model_queries']}:
            raise ValueError('Model query terminal receipt mismatch')
        for i, chunk in enumerate(episode['chunks'], 1):
            call = next(c for c in result['model_calls'] if c['candidate'] == chunk['candidate'])
            receipt = read(run / phase / 'model-replies' / f'{i:06d}.json')
            if receipt != {k: v for k, v in call.items() if k not in {'phase', 'observation'}}:
                raise ValueError('Model receipt differs from coordinator record')
            if read(run / phase / 'sim-replies' / phase / f'{i:06d}.json') != chunk:
                raise ValueError('Simulator receipt differs from episode record')
    report.update(worker_jobs_checked=len(jobs), reference_storage_bytes=reference_bytes, reference_boundaries=states)
    return report


def export(root, run_id, coordinator_job):
    run_id = label(run_id)
    run = root / 'outputs/coffee_qualification_2026-11-09' / run_id
    dest = run / 'exports'
    if (dest / 'manifest.json').is_file():
        return read(dest / 'manifest.json')
    report = audit(root, run_id, coordinator_job)
    dest.mkdir(exist_ok=False)
    publish(dest / 'audit.json', report)
    files = [(run / name, f'{run_id}/{name}') for name in ['run.json', 'result.json', 'events.jsonl']]
    for folder in ['observations', 'candidates']:
        files += [(p, f'{run_id}/{p.relative_to(run)}') for p in (run / folder).rglob('*') if p.is_file()]
    for row in read(run / 'result.json')['episodes']:
        base = root / 'outputs/dgx_limits_2026-11-04' / row['sim_job']
        files += [(base / n, f'artifacts/{row["sim_job"]}/{n}') for n in ['episode.json', 'steps.jsonl', 'task-trace.jsonl']]
    files.append((dest / 'audit.json', 'audits/coffee.json'))
    archive = dest / 'evidence.tar.gz'
    with archive.open('xb') as stream, tarfile.open(fileobj=stream, mode='w:gz') as tar:
        for path, relative in files:
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                raise ValueError('Unsafe export path')
            tar.add(path, arcname=relative, recursive=False)
    meta = {'run_id': run_id, 'archive': str(archive), 'bytes': archive.stat().st_size,
            'sha256': sha256_file(archive), 'protocol_sha256': read(run / 'run.json')['protocol_sha256'], 'audited': True}
    publish(dest / 'manifest.json', meta)
    return meta


def audit_arrays(mirror, run_id):
    report = verify_episodes(mirror / label(run_id), mirror / 'artifacts', arrays=True)
    remote = read(mirror / 'audits/coffee.json')
    if remote['summary'] != report['summary'] or remote['model_calls'] != report['model_calls'] or not remote['audited']:
        raise ValueError('Independent audit disagrees with remote audit')
    report['remote_audit_sha256'] = sha256_file(mirror / 'audits/coffee.json')
    return report
