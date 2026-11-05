"""Stdlib-only terminal audits and small exports for the fixed comparison bank."""
import json
import math
from pathlib import Path
import tarfile

from .assets import sha256_file
from .comparison import admit_start
from .core import digest
from .pilot_exchange import label, publish
from .pilot_rules import max_numeric_difference, without_images


def read(path):
    return json.loads(Path(path).read_text())


def bundle(path, schema):
    manifest = read(path / 'manifest.json')
    if manifest['schema_version'] != schema or digest({k: v for k, v in manifest.items() if k != 'digest'}) != manifest['digest']:
        raise ValueError(f'Invalid artifact manifest: {path}')
    expected = 'candidate.npz' if schema == 'wmd.candidate.v1' else 'observation.npz'
    payload = path / expected
    if (manifest['file'] != expected or payload.is_symlink() or not 0 < manifest['bytes'] < 600000 or
            payload.stat().st_size != manifest['bytes'] or sha256_file(payload) != manifest['sha256']):
        raise ValueError(f'Invalid artifact identity: {path}')
    return manifest


def validate_trace(rows, branch):
    if len(rows) != branch['actions']:
        raise ValueError('Trace/action-count mismatch')
    if not branch['valid_start']:
        if rows or branch['completed'] or branch['success'] is not None:
            raise ValueError('Invalid start must retain an unknown, unexecuted outcome')
        return {'actions': 0, 'known_outcome': False, 'time_max_abs': None}
    if not rows or not branch['completed'] or type(branch['success']) is not bool:
        raise ValueError('Admitted terminal branch lacks a completed outcome')
    if not branch['success'] and len(rows) != 500:
        raise ValueError('Failure before the declared horizon is unknown')
    time_error = 0.
    for i, row in enumerate(rows):
        command = row['actual_action']
        if (len(command) != 12 or any(type(v) not in (float, int) or not math.isfinite(v) for v in command) or
                command[7:] != [0., 0., 0., 0., -1.] or row['episode_action_index'] != i + 1 or row['step'] != i + 11 or
                type(row['success']) is not bool or (row['success'] and i != len(rows) - 1)):
            raise ValueError('Command, index or first-success contract failed')
        time_error = max(time_error, abs(row['sim_time'] - rows[0]['sim_time'] - i / 20))
    if time_error > 1e-8 or rows[-1]['success'] != branch['success']:
        raise ValueError('Simulation timing or terminal outcome mismatch')
    return {'actions': len(rows), 'known_outcome': True, 'time_max_abs': time_error}


def expected_branches(protocol, block):
    origins = protocol['environment_seeds'][2 * block:2 * block + 2]
    expected = {(o, c, s, False) for o in origins for c in protocol['candidate_seeds'] for s in protocol['continuation_seeds']}
    expected.update((o, c, protocol['technical_duplicate_seed'], True)
                    for o in origins if o in protocol['technical_duplicate_origins'] for c in protocol['candidate_seeds'])
    return expected


def audit_block(root, run_id, block, coordinator_job):
    run_id = label(run_id)
    protocol_path = root / 'configs/comparison-bank-2026-11-05.json'
    protocol = read(protocol_path)
    run = root / 'outputs/comparison_bank_2026-11-05' / run_id
    specification, result = read(run / 'run.json'), read(run / 'result.json')
    job_result = read(root / 'outputs/jobs' / label(coordinator_job) / 'result.json')
    if (job_result['state'] != 'succeeded' or result['status'] != 'completed' or result.get('cleanup_errors') or
            specification['protocol_sha256'] != sha256_file(protocol_path) or specification['protocol'] != protocol or
            specification['block'] != block or result['block'] != block):
        raise ValueError('Block did not complete cleanly under the frozen protocol')
    expected = expected_branches(protocol, block)
    addresses = [(r['origin'], r['candidate_seed'], r['continuation_seed'], r['technical_duplicate']) for r in result['branches']]
    if len(addresses) != len(set(addresses)) or set(addresses) != expected:
        raise ValueError('Missing, duplicate or substituted candidate/repetition')
    origins = protocol['environment_seeds'][2 * block:2 * block + 2]
    if set(result['origins']) != {str(o) for o in origins}:
        raise ValueError('Wrong origin panel')
    artifacts = root / 'outputs/dgx_limits_2026-11-04'
    exports = {'run.json', 'result.json'}
    checked_jobs, reference = set(), {}

    def job(name):
        name = label(name)
        if name in checked_jobs:
            return
        if read(root / 'outputs/jobs' / name / 'result.json')['state'] != 'succeeded':
            raise ValueError(f'Worker did not terminate cleanly: {name}')
        checked_jobs.add(name)

    def legal(name):
        name = label(name)
        exports.update(f'observations/{name}/{file}' for file in ['manifest.json', 'observation.npz'])
        return bundle(run / 'observations' / name, 'wmd.observation.v1')

    for origin, record in result['origins'].items():
        job(record['anchor_job'])
        base = artifacts / label(record['anchor_job'])
        anchor = legal(record['anchor']['observation'])
        reference[origin] = (read(base / 'initial-private-state.json'), read(base / 'initial-physics.json'))
        if anchor['provenance']['seed'] != int(origin) or record['anchor']['initial_success']:
            raise ValueError('Invalid frozen origin')
        if any(r['valid_start'] for r in result['branches'] if str(r['origin']) == origin) and not record['sensitivity_proposals']:
            raise ValueError('Missing declared reconstructed-input sensitivity control')
        sensitivity_input = legal(record['sensitivity_input']) if record['sensitivity_proposals'] else None
        for proposals in [record['proposals'], record['sensitivity_proposals']]:
            if proposals and set(proposals) != {str(c) for c in protocol['candidate_seeds']}:
                raise ValueError('Incomplete proposal bank')
            for seed, proposal in proposals.items():
                name = label(proposal['candidate'])
                manifest = bundle(run / 'candidates' / name, 'wmd.candidate.v1')
                if manifest != proposal['manifest'] or manifest['seed'] != int(seed):
                    raise ValueError('Proposal identity mismatch')
                expected_input = anchor if proposals is record['proposals'] else sensitivity_input
                if manifest['input_digest'] != expected_input['digest']:
                    raise ValueError('Proposal is not paired to its declared input')
                exports.update(f'candidates/{name}/{file}' for file in ['manifest.json', 'candidate.npz'])
        if set(record['proposals']) != {str(c) for c in protocol['candidate_seeds']}:
            raise ValueError('Missing frozen proposals')
        if record['sensitivity_proposals']:
            legal(record['sensitivity_input'])
        for repeat in range(4 if int(origin) in protocol['technical_duplicate_origins'] else 3):
            job(f'cb-{run_id}-e{origin}-r{repeat}-model')
    audits = []
    physics_exports = []
    for row in result['branches']:
        job(row['sim_job'])
        base = artifacts / label(row['sim_job'])
        episode = read(base / 'episode.json')
        ready = read(run / f'e{row["origin"]}-r{row["repeat"]}/sim-replies/e{row["origin"]}-c{row["candidate_seed"]}-r{row["repeat"]}/ready.json')
        current = legal(row['initial_observation'])
        check = admit_start(*reference[str(row['origin'])], read(base / 'initial-private-state.json'),
                            read(base / 'initial-physics.json'), ready['image_comparison'], protocol)
        valid = check['development_admitted'] and not ready['initial_success']
        if check != row['initial_check'] or valid != row['valid_start'] or current != ready['observation_manifest']:
            raise ValueError('Recorded start admission does not match the private audit')
        steps = [json.loads(line) for line in (base / 'steps.jsonl').read_text().splitlines()]
        trace = validate_trace(steps, row)
        if episode['actions_executed'] != row['actions'] or (valid and episode['success'] != row['success']):
            raise ValueError('Episode/outcome record mismatch')
        if row['nominal32_image_available']:
            receipt = row['nominal_receipt']
            proposal = result['origins'][str(row['origin'])]['proposals'][str(row['candidate_seed'])]
            if receipt['total_actions'] != 32 or receipt['candidate_digest'] != proposal['manifest']['digest']:
                raise ValueError('Forecast/realization pairing mismatch')
            legal(receipt['observation'])
            for file in ['initial-physics.json', 'initial-private-state.json']:
                if not (base / 'boundary32' / file).is_file():
                    raise ValueError('Missing full declared boundary32 state')
            physics_exports.append((base / 'boundary32/initial-physics.json',
                                    f'artifacts/{row["sim_job"]}/boundary32/initial-physics.json'))
        audits.append({'origin': row['origin'], 'candidate_seed': row['candidate_seed'],
                       'continuation_seed': row['continuation_seed'], 'technical_duplicate': row['technical_duplicate'],
                       'valid_start': valid, 'success': row['success'],
                       'actual_first_prefix': [s['actual_action'][:7] for s in steps[:32]], **trace})
    technical = []
    for row in result['branches']:
        if not row['technical_duplicate'] or not row['nominal32_image_available']:
            continue
        original = next(r for r in result['branches'] if r['origin'] == row['origin'] and
                        r['candidate_seed'] == row['candidate_seed'] and r['continuation_seed'] == row['continuation_seed'] and
                        not r['technical_duplicate'])
        if original['nominal32_image_available']:
            left, right = [artifacts / r['sim_job'] / 'boundary32' for r in (original, row)]
            technical.append({'origin': row['origin'], 'candidate_seed': row['candidate_seed'],
                              'physics_max_abs': max_numeric_difference(read(left / 'initial-physics.json'), read(right / 'initial-physics.json')),
                              'nonimage_private_exact': without_images(read(left / 'initial-private-state.json')) == without_images(read(right / 'initial-private-state.json'))})
    summary = {'block': block, 'run_id': run_id, 'protocol_sha256': specification['protocol_sha256'],
               'coordinator_result': job_result, 'worker_jobs_checked': len(checked_jobs), 'branches': audits,
               'technical_boundary32': technical, 'invalid_or_unknown_retained': sum(not r['valid_start'] for r in audits),
               'successful': sum(r['success'] is True for r in audits), 'failed_at_horizon': sum(r['success'] is False for r in audits),
               'audited': True, 'research_milestone_complete': False}
    return summary, run, sorted(exports), physics_exports


def export_block(destination, summary, run, files, physics):
    destination.mkdir(parents=True, exist_ok=True)
    block = summary['block']
    audit_path = destination / f'block{block}-audit.json'
    publish(audit_path, summary)
    archive = destination / f'block{block}.tar.gz'
    with archive.open('xb') as stream:
        with tarfile.open(fileobj=stream, mode='w:gz') as tar:
            for relative in files:
                path = run / relative
                if path.is_symlink() or not path.resolve().is_relative_to(run.resolve()):
                    raise ValueError('Unexpected export path')
                tar.add(path, arcname=str(Path(run.name) / relative), recursive=False)
            for path, relative in physics:
                tar.add(path, arcname=relative, recursive=False)
            tar.add(audit_path, arcname=f'audits/block{block}.json', recursive=False)
    manifest = {'block': block, 'run_id': run.name, 'archive': str(archive), 'bytes': archive.stat().st_size,
                'sha256': sha256_file(archive), 'protocol_sha256': summary['protocol_sha256'], 'audited': True}
    publish(destination / f'block{block}.json', manifest)
    return manifest
