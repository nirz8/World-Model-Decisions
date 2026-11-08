"""Read-only completed-origin audits and exports for the fixed contact pilot."""
import json
from pathlib import Path
import tarfile

from .assets import sha256_file
from .comparison import admit_start, summarize_origin
from .comparison_execution import bundle
from .contact_decisions import require_boundary, validate_prefix, validate_trace
from .pilot_exchange import label, publish


def read(path):
    return json.loads(Path(path).read_text())


def audit_origin(root, run_id, origin):
    if origin not in (206, 207, 208, 209):
        raise ValueError('Origin outside frozen pilot')
    run_id = label(run_id)
    run = root / 'outputs/contact_decisions_2026-11-08' / run_id
    spec = read(run / 'run.json')
    protocol = spec['protocol']
    if spec['protocol_sha256'] != sha256_file(root / 'configs/contact-decisions-2026-11-08.json'):
        raise ValueError('Protocol mismatch')
    for file, digest in spec['frozen_files'].items():
        if sha256_file(root / file) != digest:
            raise ValueError('Frozen execution source changed')
    record = read(run / f'origin-{origin}-completed.json')
    artifacts = root / 'outputs/dgx_limits_2026-11-04'
    legal, candidates, extra, checked_jobs = set(), set(), [], set()
    source_hashes = {}

    def job(name):
        label(name)
        result = read(root / 'outputs/jobs' / name / 'result.json')
        if result['state'] != 'succeeded':
            raise ValueError('Worker has not terminated successfully')
        checked_jobs.add(name)
        return artifacts / name

    def observation(name, count=None):
        label(name)
        manifest = bundle(run / 'observations' / name, 'wmd.observation.v1')
        if count is not None:
            require_boundary(manifest, origin, count)
        legal.add(name)
        return manifest

    def proposal(candidate):
        name = label(candidate['candidate'])
        manifest = bundle(run / 'candidates' / name, 'wmd.candidate.v1')
        if manifest != candidate['manifest']:
            raise ValueError('Candidate manifest differs from generation record')
        candidates.add(name)
        return manifest

    def state(base, boundary=''):
        p = base / boundary
        for name in ['initial-private-state.json', 'initial-physics.json']:
            source_hashes[str((p / name).relative_to(root))] = sha256_file(p / name)
        return read(p / 'initial-private-state.json'), read(p / 'initial-physics.json')

    anchor_base = job(record['anchor_job'])
    initial = record['initial']
    observation(initial['observation'], 0)
    anchor_episode = read(anchor_base / 'episode.json')
    anchor_steps = [json.loads(line) for line in (anchor_base / 'steps.jsonl').read_text().splitlines()]
    prefix_actions = [r['actual_action'][:7] for r in anchor_steps]
    validate_trace(anchor_steps, prefix_actions, anchor_episode['completed'], anchor_episode['success'],
                   read(anchor_base/'initial-physics.json')['time'])
    if anchor_episode['actions_executed'] != len(anchor_steps) or len(anchor_steps) > 240:
        raise ValueError('Anchor prefix action count mismatch')
    previous = observation(initial['observation'], 0)
    offset = 0
    for chunk in record['prefix_chunks']:
        manifest = proposal(chunk)
        receipt = chunk['receipt']
        if (receipt['candidate_digest'] != manifest['digest'] or manifest['input_digest'] != previous['digest'] or
                receipt['requested_steps'] != 16 or receipt['steps'] != anchor_steps[offset:offset+receipt['steps_executed']]):
            raise ValueError('Prefix candidate/receipt mismatch')
        offset += receipt['steps_executed']
        previous = observation(receipt['observation'], receipt['total_actions'])
    if offset != len(anchor_steps):
        raise ValueError('Prefix receipts do not cover actual trace')
    rows = []
    if record['status'] == 'prefix_success_no_decision':
        if not anchor_episode['success']:
            raise ValueError('Unavailable decision lacks prefix success')
        job(f'cd-{run_id}-e{origin}-r0-model')
        for repeat, stream in enumerate(protocol['continuation_seeds']):
            for seed in protocol['candidate_seeds']:
                rows.append({'origin': origin, 'candidate_seed': seed, 'continuation_seed': stream,
                             'repeat': repeat, 'valid_start': False, 'completed': False, 'success': None,
                             'unavailable_reason': record['status'], 'nominal32_image_available': False,
                             'technical_duplicate': False})
    else:
        if record['status'] != 'completed' or len(anchor_steps) != 240 or anchor_episode['success'] is not None:
            raise ValueError('Invalid completed decision anchor')
        prefix = read(run / 'prefixes' / f'origin{origin}.json')
        validate_prefix(prefix, origin)
        if prefix['actions'] != prefix_actions:
            raise ValueError('Frozen prefix differs from actual anchor commands')
        initial_state = state(anchor_base)
        decision_state = state(anchor_base, 'decision')
        anchor = observation(record['anchor']['observation'], 240)
        for seeds, input_manifest in [(record['proposals'], anchor),
                (record['sensitivity_proposals'], observation(record['sensitivity_input'], 240) if record['sensitivity_proposals'] else None)]:
            if seeds and set(seeds) != {'195', '196', '197'}:
                raise ValueError('Incomplete candidate bank')
            for seed, item in seeds.items():
                manifest = proposal(item)
                if manifest['seed'] != int(seed) or manifest['input_digest'] != input_manifest['digest']:
                    raise ValueError('Candidate is not paired to its declared anchor/input')
        if set(record['proposals']) != {'195', '196', '197'}:
            raise ValueError('Missing frozen candidates')
        for repeat, stream in enumerate(protocol['continuation_seeds']):
            job(f'cd-{run_id}-e{origin}-r{repeat}-model')
            for seed in protocol['candidate_seeds']:
                session = f'e{origin}-c{seed}-r{repeat}'
                row = read(run / f'{session}.json')
                if (row['origin'], row['candidate_seed'], row['continuation_seed'], row['repeat']) != (origin, seed, stream, repeat):
                    raise ValueError('Wrong branch identity')
                base = job(row['sim_job'])
                ready = read(run / f'e{origin}-r{repeat}/sim-replies/{session}/ready.json')
                observation(ready['initial_observation'], 0)
                observation(ready['observation'], ready['total_actions'])
                reset = admit_start(*initial_state, *state(base), ready['initial_image_comparison'], protocol)
                check = {'development_admitted': False, 'reason': 'decision boundary not reached'}
                if ready['total_actions'] == 240 and not ready['initial_success']:
                    check = admit_start(*decision_state, *state(base, 'decision'), ready['image_comparison'], protocol)
                valid = reset['development_admitted'] and check['development_admitted']
                admission = read(run / f'{session}-admission.json')
                if (reset != row['reset_check'] or check != row['initial_check'] or valid != row['valid_start'] or
                        any(admission[k] != row[k] for k in ['valid_start', 'initial_check', 'reset_check'])):
                    raise ValueError('Recorded pre-execution admission differs from recomputed state audit')
                episode = read(base / 'episode.json')
                steps = [json.loads(line) for line in (base / 'steps.jsonl').read_text().splitlines()]
                validate_trace(steps, prefix_actions, episode['completed'], episode['success'],
                               read(base/'initial-physics.json')['time'])
                if episode['actions_executed'] != row['actions'] or len(steps) != row['actions']:
                    raise ValueError('Branch trace count mismatch')
                if valid and (episode['success'] != row['success'] or not episode['completed'] or not row['completed']):
                    raise ValueError('Admitted branch lacks a correct terminal outcome')
                if not valid and (row['completed'] or row['success'] is not None or len(steps) > 240 or episode['chunks']):
                    raise ValueError('Invalid decision must remain unknown and unexecuted after replay')
                chunk_offset = len(steps) - sum(c['steps_executed'] for c in episode['chunks'])
                if valid and chunk_offset != 240:
                    raise ValueError('Post-decision commands do not follow the full frozen prefix')
                previous = ready['observation_manifest']
                for index, chunk in enumerate(episode['chunks']):
                    manifest = bundle(run / 'candidates' / label(chunk['candidate']), 'wmd.candidate.v1')
                    candidates.add(chunk['candidate'])
                    if manifest['digest'] != chunk['candidate_digest']:
                        raise ValueError('Executed candidate identity mismatch')
                    if index == 0 and (manifest != record['proposals'][str(seed)]['manifest'] or chunk['requested_steps'] != 32):
                        raise ValueError('First branch execution is not its declared full candidate')
                    if index and (manifest['input_digest'] != previous['digest'] or
                                  chunk['requested_steps'] != min(16,500-chunk_offset)):
                        raise ValueError('Continuation input or total episode budget differs')
                    if chunk['steps'] != steps[chunk_offset:chunk_offset + chunk['steps_executed']]:
                        raise ValueError('Receipt commands differ from actual trace')
                    chunk_offset += chunk['steps_executed']
                    previous = observation(chunk['observation'], chunk['total_actions'])
                if valid and row['nominal32_image_available'] != (episode['chunks'][0]['total_actions'] == 272):
                    raise ValueError('Early-success/nominal-image coverage mismatch')
                task = [json.loads(line) for line in (base / 'task-trace.jsonl').read_text().splitlines()]
                if len(task) != len(steps) or any(t['episode_action_index'] != s['episode_action_index'] or
                        ((not t['microwave_on'] and t['gripper_stop_button_distance'] > .15) != s['success'])
                        for t, s in zip(task, steps)):
                    raise ValueError('Analyst task-state trace differs from task predicate')
                for name in ['episode.json', 'steps.jsonl', 'task-trace.jsonl']:
                    extra.append((base / name, f'artifacts/{row["sim_job"]}/{name}'))
                rows.append(row)
        if any(r['valid_start'] for r in rows) and not record['sensitivity_proposals']:
            raise ValueError('Missing reconstructed-input sensitivity control')
    summary = {'audited': True, 'origin': origin, 'branches': rows, 'worker_jobs_checked': len(checked_jobs),
               'source_file_hashes': source_hashes, 'protocol_sha256': spec['protocol_sha256'],
               'anchor_trace_sha256': sha256_file(anchor_base / 'steps.jsonl')}
    return run, spec, record, summary, legal, candidates, extra


def export_origin(root, run_id, origin):
    destination = root / 'outputs/contact_decisions_2026-11-08' / label(run_id) / 'exports'
    manifest_file = destination / f'origin{origin}.json'
    if manifest_file.is_file():
        manifest = read(manifest_file)
        if sha256_file(Path(manifest['archive'])) != manifest['sha256']:
            raise ValueError('Existing export archive changed')
        return manifest
    run, spec, record, summary, legal, candidates, extra = audit_origin(root, run_id, origin)
    destination.mkdir(exist_ok=True)
    export = destination / f'origin{origin}'
    export.mkdir()
    publish(export / 'run.json', spec)
    publish(export / 'result.json', {'status': 'completed_origin', 'origins': {str(origin): record}, 'branches': summary['branches']})
    publish(export / 'audit.json', summary)
    files = [(export / name, f'origin{origin}/{name}') for name in ['run.json', 'result.json', 'audit.json']]
    prefix_file = run / 'prefixes' / f'origin{origin}.json'
    if prefix_file.is_file():
        files.append((prefix_file, f'origin{origin}/prefixes/origin{origin}.json'))
    for name in legal:
        files.extend((run / 'observations' / name / f, f'origin{origin}/observations/{name}/{f}') for f in ['manifest.json','observation.npz'])
    for name in candidates:
        files.extend((run / 'candidates' / name / f, f'origin{origin}/candidates/{name}/{f}') for f in ['manifest.json','candidate.npz'])
    files.extend((source, f'origin{origin}/{relative}') for source, relative in extra)
    archive = destination / f'origin{origin}.tar.gz'
    with archive.open('xb') as stream, tarfile.open(fileobj=stream, mode='w:gz') as tar:
        for source, relative in sorted(files, key=lambda pair: pair[1]):
            if source.is_symlink() or not source.resolve().is_relative_to(root.resolve()):
                raise ValueError('Unsafe export path')
            tar.add(source, arcname=relative, recursive=False)
    manifest = {'origin': origin, 'audited': True, 'archive': str(archive), 'bytes': archive.stat().st_size,
                'sha256': sha256_file(archive), 'protocol_sha256': spec['protocol_sha256']}
    publish(manifest_file, manifest)
    return manifest
