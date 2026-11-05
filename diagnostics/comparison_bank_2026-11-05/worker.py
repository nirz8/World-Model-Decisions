"""Bounded reference-model or fresh-episode worker for the frozen comparison bank."""
import argparse
import json
from pathlib import Path
import time
from wmd.pilot_exchange import label, publish, receive

ROOT = Path('/pilot')
OUT = Path('/outputs')


def model_worker():
    import numpy as np
    import torch
    from wmd.adapters.cosmos import CosmosCandidateModel
    from wmd.observation_bundle import read_bundle
    from wmd.candidate_bundle import write_candidate
    began = time.monotonic()
    model = CosmosCandidateModel(execution_profile='torch-reference', precision='bfloat16')
    publish(ROOT / 'replies/ready.json', {'status': 'ready', 'load_seconds': time.monotonic() - began,
                                        'runtime_profile': model.runtime_profile})
    for index in range(1, 102):
        response = ROOT / 'replies' / f'{index:06d}.json'
        try:
            cmd = receive(ROOT / 'control' / f'{index:06d}.json', timeout=700)
            if cmd == {'kind': 'stop'}:
                publish(response, {'status': 'stopped', 'queries': index - 1})
                return
            if index > 100 or set(cmd) != {'kind', 'observation', 'candidate', 'seed'} or cmd['kind'] != 'generate':
                raise ValueError('Unexpected model request or query cap')
            if type(cmd['seed']) is not int or cmd['seed'] not in {195, 196, 197}:
                raise ValueError('Seed outside frozen bank')
            obs, manifest = read_bundle(ROOT / 'observations' / label(cmd['observation']))
            torch.cuda.reset_peak_memory_stats()
            began = time.monotonic()
            prediction = model.generate(obs, manifest['instruction'], cmd['seed'])
            torch.cuda.synchronize()
            name = label(cmd['candidate'])
            candidate = write_candidate(ROOT / 'candidates' / name,
                                        {'actions': np.asarray(prediction['actions']), **prediction['future_image_predictions']},
                                        manifest['digest'], cmd['seed'], prediction['value_prediction'], model.runtime_profile)
            publish(response, {'status': 'generated', 'candidate': name, 'manifest': candidate,
                               'seconds': time.monotonic() - began,
                               'peak_allocated_bytes': torch.cuda.max_memory_allocated()})
        except Exception as exc:
            publish(response, {'status': 'error', 'error': repr(exc)})
            raise


def simulator_worker(seed, session, reference):
    import numpy as np
    from wmd.adapters.robocasa import RoboCasaSimulator
    from wmd.observation_bundle import IMAGES, KEYS, read_bundle, write_bundle
    from wmd.candidate_bundle import read_candidate
    from wmd.pilot_snapshot import snapshot
    sim = RoboCasaSimulator()
    start = time.monotonic()
    report = {'scope': 'DGX reference comparison-bank development', 'environment_seed': seed,
              'success': None, 'actions_executed': 0, 'completed': False, 'chunks': []}
    success = False

    def observation():
        obs = sim.observe()
        name = f'{session}-obs{report["actions_executed"]:04d}'
        manifest = write_bundle(ROOT / 'observations' / name, {k: obs[k] for k in KEYS}, sim.env.get_ep_meta()['lang'],
                                {'task': sim.task, 'layout': 1, 'style': 1, 'seed': seed,
                                 'boundary': 'initial' if not report['actions_executed'] else f'after{report["actions_executed"]}',
                                 'settling_steps': 10})
        return {'observation': name, 'observation_manifest': manifest}

    try:
        sim.reset(seed)
        if sim.env.control_freq != 20 or sim.env.action_dim != 12:
            raise ValueError('Runtime action/control contract differs')
        snapshot(sim, OUT)
        current = observation()
        obs = sim.observe()
        image_delta = None
        if reference:
            old, _ = read_bundle(ROOT / 'observations' / reference)
            deltas = [np.abs(obs[k].astype(np.int16) - old[k].astype(np.int16)) for k in IMAGES]
            image_delta = {'max_abs': max(int(d.max()) for d in deltas),
                           'changed_channels': sum(int(np.count_nonzero(d)) for d in deltas),
                           'per_camera': {k: {'max_abs': int(d.max()), 'changed_channels': int(np.count_nonzero(d))}
                                          for k, d in zip(IMAGES, deltas)},
                           'proprio_exact': all(np.array_equal(obs[k], old[k]) for k in KEYS if k not in IMAGES),
                           'views_distinct': all(not np.array_equal(obs[a], obs[b])
                                                 for i, a in enumerate(IMAGES) for b in IMAGES[i + 1:])}
        publish(ROOT / 'replies/ready.json', {'status': 'ready', **current,
                                            'initial_success': bool(sim.env._check_success()),
                                            'image_comparison': image_delta,
                                            'reset_seconds': time.monotonic() - start})
        with (OUT / 'steps.jsonl').open('x') as trace:
            for index in range(1, 100):
                response = ROOT / 'replies' / f'{index:06d}.json'
                try:
                    cmd = receive(ROOT / 'control' / f'{index:06d}.json', timeout=200)
                    if cmd == {'kind': 'stop'}:
                        report['completed'] = success or report['actions_executed'] == 500
                        report['success'] = success if report['completed'] else None
                        publish(response, {'status': 'stopped', 'completed': report['completed']})
                        return
                    if set(cmd) != {'kind', 'candidate', 'candidate_input_digest', 'current_input_digest', 'steps'} or cmd['kind'] != 'step':
                        raise ValueError('Unexpected simulator request')
                    if cmd['current_input_digest'] != current['observation_manifest']['digest']:
                        raise ValueError('Stale simulator observation')
                    # Only the first frozen action chunk may use the anchor image;
                    # the coordinator must have recorded the development start audit.
                    if report['actions_executed'] and cmd['candidate_input_digest'] != cmd['current_input_digest']:
                        raise ValueError('Continuation must use the actual current legal observation')
                    if not report['actions_executed']:
                        if not reference or cmd['steps'] != 32:
                            raise ValueError('First plan must execute the declared full32 anchor candidate')
                        _, anchor = read_bundle(ROOT / 'observations' / reference)
                        if cmd['candidate_input_digest'] != anchor['digest']:
                            raise ValueError('First candidate is not paired to the declared anchor')
                    if success or report['actions_executed'] >= 500 or type(cmd['steps']) is not int or cmd['steps'] not in {4, 16, 32}:
                        raise ValueError('Invalid action count/terminal episode')
                    arrays, manifest = read_candidate(ROOT / 'candidates' / label(cmd['candidate']), cmd['candidate_input_digest'])
                    began = time.monotonic()
                    steps = []
                    for action in arrays['actions'][:min(cmd['steps'], 500 - report['actions_executed'])]:
                        result = sim.step(action)
                        row = {k: result[k] for k in ['actual_action', 'step', 'sim_time', 'reward', 'done', 'success']}
                        report['actions_executed'] += 1
                        row['episode_action_index'] = report['actions_executed']
                        trace.write(json.dumps(row) + '\n')
                        trace.flush()
                        steps.append(row)
                        if result['success']:
                            success = True
                            break
                        if result['done']:
                            raise RuntimeError('Unexpected termination without success')
                    if report['actions_executed'] == 32:
                        (OUT / 'boundary32').mkdir()
                        snapshot(sim, OUT / 'boundary32')
                    current = observation()
                    receipt = {'status': 'stepped', **current, 'candidate': cmd['candidate'],
                               'candidate_digest': manifest['digest'], 'requested_steps': cmd['steps'],
                               'steps_executed': len(steps), 'total_actions': report['actions_executed'],
                               'success': success, 'terminal': success or report['actions_executed'] == 500,
                               'seconds': time.monotonic() - began, 'steps': steps}
                    report['chunks'].append(receipt)
                    publish(response, receipt)
                except Exception as exc:
                    publish(response, {'status': 'error', 'error': repr(exc)})
                    raise
    finally:
        sim.close()
        report['total_seconds'] = time.monotonic() - start
        publish(OUT / 'episode.json', report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('role', choices=['model', 'simulator'])
    parser.add_argument('--seed', type=int, choices=range(198, 206))
    parser.add_argument('--session', default='anchor')
    parser.add_argument('--reference-observation')
    args = parser.parse_args()
    if args.role == 'model':
        model_worker()
    else:
        simulator_worker(args.seed, label(args.session), label(args.reference_observation) if args.reference_observation else None)


if __name__ == '__main__':
    main()
