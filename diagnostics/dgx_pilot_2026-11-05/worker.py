"""Resident model or one fresh simulator episode, with separate legal mounts."""
import argparse
import json
from pathlib import Path
import time

from wmd.pilot_exchange import label, publish, receive

ROOT = Path('/pilot')
OUT = Path('/outputs')


def model_worker(limit):
    import numpy as np
    import torch
    from wmd.adapters.cosmos import CosmosCandidateModel
    from wmd.observation_bundle import read_bundle
    from wmd.candidate_bundle import write_candidate
    start = time.monotonic()
    model = CosmosCandidateModel(execution_profile='torch-reference', precision='bfloat16')
    publish(ROOT / 'replies/ready.json', {'status': 'ready', 'load_seconds': time.monotonic() - start,
                                        'runtime_profile': model.runtime_profile})
    for index in range(1, limit + 2):
        response = ROOT / 'replies' / f'{index:06d}.json'
        try:
            cmd = receive(ROOT / 'control' / f'{index:06d}.json')
            if cmd == {'kind': 'stop'}:
                publish(response, {'status': 'stopped', 'queries': index - 1})
                return
            if index > limit or set(cmd) != {'kind', 'observation', 'candidate', 'seed'} or cmd['kind'] != 'generate':
                raise ValueError('Unexpected model request or query budget exceeded')
            obs, manifest = read_bundle(ROOT / 'observations' / label(cmd['observation']))
            if type(cmd['seed']) is not int or cmd['seed'] not in {195, 196}:
                raise ValueError('Unexpected pilot proposal seed')
            name = label(cmd['candidate'])
            torch.cuda.reset_peak_memory_stats()
            began = time.monotonic()
            prediction = model.generate(obs, manifest['instruction'], cmd['seed'])
            torch.cuda.synchronize()
            candidate = write_candidate(ROOT / 'candidates' / name,
                                        {'actions': np.asarray(prediction['actions']), **prediction['future_image_predictions']},
                                        manifest['digest'], cmd['seed'], prediction['value_prediction'], model.runtime_profile)
            publish(response, {'status': 'generated', 'candidate': name, 'manifest': candidate,
                               'seconds': time.monotonic() - began,
                               'peak_allocated_bytes': torch.cuda.max_memory_allocated()})
        except Exception as exc:
            publish(response, {'status': 'error', 'error': repr(exc)})
            raise
    raise RuntimeError('Model worker did not receive stop')


def simulator_worker(seed, session):
    from wmd.adapters.robocasa import RoboCasaSimulator
    from wmd.observation_bundle import KEYS, write_bundle
    from wmd.candidate_bundle import read_candidate
    from wmd.pilot_snapshot import snapshot
    sim = RoboCasaSimulator()
    start = time.monotonic()
    report = {'scope': 'reference-profile qualification pilot', 'environment_seed': seed,
              'success': None, 'actions_executed': 0, 'completed': False, 'chunks': []}
    success = False

    def observation():
        obs = sim.observe()
        name = f'{session}-obs{report["actions_executed"]:04d}'
        manifest = write_bundle(ROOT / 'observations' / name, {k: obs[k] for k in KEYS},
                                sim.env.get_ep_meta()['lang'],
                                {'task': 'TurnOffMicrowave', 'layout': 1, 'style': 1, 'seed': seed,
                                 'boundary': 'initial' if report['actions_executed'] == 0 else f'after{report["actions_executed"]}',
                                 'settling_steps': 10})
        return {'observation': name, 'observation_manifest': manifest}

    try:
        sim.reset(seed)
        assert sim.env.control_freq == 20 and sim.env.action_dim == 12
        snapshot(sim, OUT)
        current = observation()
        report['reset_seconds'] = time.monotonic() - start
        publish(ROOT / 'replies/ready.json', {'status': 'ready', **current,
                                            'reset_seconds': report['reset_seconds'],
                                            'initial_success': bool(sim.env._check_success())})
        with (OUT / 'steps.jsonl').open('x') as trace:
            for index in range(1, 100):
                response = ROOT / 'replies' / f'{index:06d}.json'
                try:
                    cmd = receive(ROOT / 'control' / f'{index:06d}.json')
                    if cmd == {'kind': 'stop'}:
                        # Only first success or the full action horizon supplies a completed outcome.
                        report['completed'] = success or report['actions_executed'] == 500
                        report['success'] = success if report['completed'] else None
                        publish(response, {'status': 'stopped', 'completed': report['completed'],
                                           'success': report['success'], 'actions_executed': report['actions_executed']})
                        return
                    if set(cmd) != {'kind', 'candidate', 'input_digest', 'steps'} or cmd['kind'] != 'step':
                        raise ValueError('Unexpected simulator request')
                    if success or report['actions_executed'] >= 500 or type(cmd['steps']) is not int or cmd['steps'] not in {4, 16, 32}:
                        raise ValueError('Invalid action count or episode already ended')
                    if cmd['input_digest'] != current['observation_manifest']['digest']:
                        raise ValueError('Candidate does not match the current simulator observation')
                    arrays, manifest = read_candidate(ROOT / 'candidates' / label(cmd['candidate']), cmd['input_digest'])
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
                            raise RuntimeError('Unexpected simulator termination without task success')
                    current = observation()
                    receipt = {'status': 'stepped', **current, 'candidate_digest': manifest['digest'],
                               'candidate': cmd['candidate'], 'requested_steps': cmd['steps'], 'steps': steps,
                               'steps_executed': len(steps), 'total_actions': report['actions_executed'],
                               'success': success, 'terminal': success or report['actions_executed'] == 500,
                               'seconds': time.monotonic() - began}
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
    parser.add_argument('--limit', type=int, choices=[96, 122], default=96)
    parser.add_argument('--seed', type=int, choices=[195, 196, 197], default=195)
    parser.add_argument('--session', default='episode')
    args = parser.parse_args()
    if args.role == 'model':
        model_worker(args.limit)
    else:
        simulator_worker(args.seed, label(args.session))


if __name__ == '__main__':
    main()
