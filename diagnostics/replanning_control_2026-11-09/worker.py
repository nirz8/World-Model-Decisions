"""Bounded cached-fragment control; replay the frozen prefix without inference."""
import argparse
import json
from pathlib import Path
import sys
import time

from wmd.pilot_exchange import label, publish, receive
from wmd.contact_decisions import validate_prefix
from wmd.replanning import step_contract, validate_fragment

ROOT = Path('/pilot')
OUT = Path('/outputs')


def simulator_worker(seed, session, arm, reference):
    mode = "branch"
    fragment = json.loads((ROOT / "fragments" / f"origin{seed}-{arm}.json").read_text())
    validate_fragment(fragment, seed)
    import numpy as np
    from wmd.adapters.robocasa import RoboCasaSimulator
    from wmd.observation_bundle import IMAGES, KEYS, read_bundle, write_bundle
    from wmd.candidate_bundle import read_candidate
    from wmd.pilot_snapshot import snapshot
    sim = RoboCasaSimulator()
    start = time.monotonic()
    report = {'scope': 'cached-fragment replanning control', 'arm': arm, 'fragment': fragment, 'mode': mode, 'environment_seed': seed,
              'success': None, 'actions_executed': 0, 'completed': False, 'chunks': []}
    success = False
    first_done = False

    def observation():
        obs = sim.observe()
        count = report['actions_executed']
        name = f'{session}-obs{count:04d}'
        manifest = write_bundle(ROOT / 'observations' / name, {k: obs[k] for k in KEYS}, sim.env.get_ep_meta()['lang'],
                                {'task': sim.task, 'layout': 1, 'style': 1, 'seed': seed,
                                 'boundary': 'initial' if not count else f'after{count}', 'settling_steps': 10})
        return {'observation': name, 'observation_manifest': manifest}

    def capture(name):
        destination = OUT / name
        destination.mkdir()
        snapshot(sim, destination)

    def image_delta(reference_name):
        old, _ = read_bundle(ROOT / 'observations' / reference_name)
        obs = sim.observe()
        deltas = {k: np.abs(obs[k].astype(np.int16) - old[k].astype(np.int16)) for k in IMAGES}
        return {'max_abs': max(int(d.max()) for d in deltas.values()),
                'changed_channels': sum(int(np.count_nonzero(d)) for d in deltas.values()),
                'proprio_exact': all(np.array_equal(obs[k], old[k]) for k in KEYS if k not in IMAGES),
                'views_distinct': all(not np.array_equal(obs[a], obs[b]) for i, a in enumerate(IMAGES) for b in IMAGES[i+1:])}

    def execute_action(action, kind, trace, task_trace):
        nonlocal success
        result = sim.step(action)
        if result['actual_action'] != [float(x) for x in action] + [0., 0., 0., 0., -1.]:
            raise ValueError('Adapter changed requested action')
        report['actions_executed'] += 1
        row = {k: result[k] for k in ['actual_action', 'step', 'sim_time', 'reward', 'done', 'success']}
        row.update(episode_action_index=report['actions_executed'], command_kind=kind)
        trace.write(json.dumps(row) + '\n')
        trace.flush()
        fixture = sim.env.microwave
        button_id = sim.env.sim.model.geom_name2id(f'{fixture.naming_prefix}stop_button')
        gripper = sim.env.sim.data.site_xpos[sim.env.robots[0].eef_site_id['right']]
        task_trace.write(json.dumps({'episode_action_index': report['actions_executed'],
                         'microwave_on': bool(fixture.get_state()['turned_on']),
                         'stop_contact': bool(sim.env.check_contact(sim.env.robots[0].gripper['right'], f'{fixture.name}_stop_button')),
                         'start_contact': bool(sim.env.check_contact(sim.env.robots[0].gripper['right'], f'{fixture.name}_start_button')),
                         'door_open': bool(fixture.get_door_state(sim.env)['door'] > .005),
                         'gripper_stop_button_distance': float(np.linalg.norm(gripper - sim.env.sim.data.geom_xpos[button_id]))}) + '\n')
        task_trace.flush()
        if result['success']:
            success = True
        elif result['done']:
            raise RuntimeError('Unexpected termination without success')
        return row

    try:
        sim.reset(seed)
        if sim.env.control_freq != 20 or sim.env.action_dim != 12:
            raise ValueError('Runtime action/control contract differs')
        snapshot(sim, OUT)
        initial = observation()
        prefix = None
        anchor_digest = None
        initial_delta = decision_delta = None
        if mode == 'branch':
            prefix = json.loads((ROOT / 'prefixes' / f'origin{seed}.json').read_text())
            actions = validate_prefix(prefix, seed)
            initial_delta = image_delta(prefix['initial_observation'])
            _, anchor = read_bundle(ROOT / 'observations' / reference)
            anchor_digest = anchor['digest']
        with (OUT / 'steps.jsonl').open('x') as trace, (OUT / 'task-trace.jsonl').open('x') as task_trace:
            current = initial
            if mode == 'branch':
                for action in actions:
                    execute_action(action, 'frozen_prefix', trace, task_trace)
                    if report['actions_executed'] % 16 == 0 or success:
                        current = observation()
                    if success:
                        break
                if report['actions_executed'] == 240:
                    capture('decision')
                    decision_delta = image_delta(reference)
            publish(ROOT / 'replies/ready.json', {'status': 'ready', **current,
                    'initial_observation': initial['observation'], 'initial_observation_manifest': initial['observation_manifest'],
                    'initial_success': bool(sim.env._check_success()), 'total_actions': report['actions_executed'],
                    'initial_image_comparison': initial_delta, 'image_comparison': decision_delta,
                    'reset_and_replay_seconds': time.monotonic() - start})
            for index in range(1, 101):
                response = ROOT / 'replies' / f'{index:06d}.json'
                try:
                    cmd = receive(ROOT / 'control' / f'{index:06d}.json', timeout=200)
                    if cmd == {'kind': 'stop'}:
                        report['completed'] = success or report['actions_executed'] == 500
                        report['success'] = success if report['completed'] else None
                        publish(response, {'status': 'stopped', 'completed': report['completed']})
                        return
                    offset, count = step_contract(report['actions_executed'], first_done, cmd,
                                                  current['observation_manifest']['digest'], fragment, success)
                    name = fragment['candidate'] if not first_done else label(cmd['candidate'])
                    source = fragment['candidate_input_digest'] if not first_done else cmd['candidate_input_digest']
                    arrays, manifest = read_candidate(ROOT / 'candidates' / name, source)
                    if not first_done:
                        validate_fragment(fragment, seed, manifest)
                    began = time.monotonic()
                    steps = []
                    kind = 'cached_fragment' if not first_done else 'continuation'
                    for action in arrays['actions'][offset:offset + count]:
                        steps.append(execute_action(action, kind, trace, task_trace))
                        if success:
                            break
                    if mode == 'branch' and not first_done:
                        first_done = True
                    if mode == 'anchor' and report['actions_executed'] == 240:
                        capture('decision')
                    if mode == 'branch' and report['actions_executed'] == 256:
                        capture('after_fragment')
                    current = observation()
                    receipt = {'status': 'stepped', **current, 'candidate': name, 'candidate_offset': offset,
                               'candidate_digest': manifest['digest'], 'requested_steps': count,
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
    parser.add_argument('--seed', type=int, choices=range(206, 210))
    parser.add_argument('--session')
    parser.add_argument('--arm', choices=['old_tail', 'fresh_plan'])
    parser.add_argument('--reference-observation')
    args = parser.parse_args()
    if args.role == 'model':
        # Reuse the unchanged, qualified model port and seed/query limits.
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison_bank_2026-11-05'))
        from worker import model_worker
        model_worker()
    else:
        simulator_worker(args.seed, label(args.session), args.arm,
                         label(args.reference_observation) if args.reference_observation else None)


if __name__ == '__main__':
    main()
