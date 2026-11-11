"""Frozen mug-plan replay; no arbitrary restoration or private model inputs."""
import argparse
import gzip
import json
from pathlib import Path
import sys
import time

from wmd.assets import sha256_file
from wmd.coffee_qualification import INSTRUCTION
from wmd.coffee_plans import step_contract
from wmd.independent_cases import validate_prefix
from wmd.pilot_exchange import label, publish, receive

ROOT, OUT = Path('/pilot'), Path('/outputs')


def simulator_worker(seed, session, arm, candidate_seed, stream):
    import numpy as np
    from robocasa.utils import object_utils as OU
    from wmd.adapters.robocasa import RoboCasaSimulator
    from wmd.observation_bundle import IMAGES, KEYS, read_bundle, write_bundle
    from wmd.candidate_bundle import read_candidate
    from wmd.pilot_snapshot import snapshot
    prefix = json.loads((ROOT / 'prefixes' / f'origin{seed}.json').read_text())
    actions = validate_prefix(prefix, seed)
    sim = RoboCasaSimulator(task='CoffeeSetupMug')
    report = {'origin': seed, 'arm': arm, 'candidate_seed': candidate_seed, 'continuation_seed': stream,
              'actions_executed': 0, 'success': None, 'completed': False, 'chunks': [], 'references': {},
              'nominal32_receipt': None}
    start = time.monotonic()
    success, first_done, storage = False, False, 0

    def task_row():
        e = sim.env
        obj = e.sim.data.body_xpos[e.obj_body_id['obj']].copy()
        gripper = e.sim.data.site_xpos[e.robots[0].eef_site_id['right']].copy()
        target = e.sim.data.site_xpos[e.sim.model.site_name2id(e.coffee_machine.naming_prefix+'receptacle_place_site')].copy()
        return {'episode_action_index': report['actions_executed'], 'object_position': obj.tolist(),
                'object_quaternion_wxyz': e.sim.data.body_xquat[e.obj_body_id['obj']].tolist(),
                'gripper_site_position': gripper.tolist(), 'target_site_position': target.tolist(),
                'target_xy_distance': float(np.linalg.norm(obj[:2]-target[:2])),
                'target_abs_z_distance': float(abs(obj[2]-target[2])),
                'gripper_object_distance': float(np.linalg.norm(obj-gripper)),
                'gripper_qpos': sim.observe()['robot0_gripper_qpos'].tolist(),
                'both_finger_contact_proxy': bool(e._check_grasp(e.robots[0].gripper['right'], e.objects['obj'])),
                'counter_contact': bool(OU.check_obj_fixture_contact(e, 'obj', e.counter)),
                'coffee_machine_contact': bool(OU.check_obj_fixture_contact(e, 'obj', e.coffee_machine)),
                'native_success': bool(e._check_success())}

    def observation():
        count = report['actions_executed']; obs = sim.observe(); name = f'{session}-obs{count:04d}'
        m = write_bundle(ROOT / 'observations' / name, {k: obs[k] for k in KEYS}, INSTRUCTION,
                         {'task': sim.task, 'layout': 1, 'style': 1, 'seed': seed,
                          'boundary': 'initial' if count == 0 else f'after{count}', 'settling_steps': 10})
        return {'observation': name, 'observation_manifest': m}

    def capture(name):
        nonlocal storage
        dest = OUT / name; dest.mkdir()
        state = snapshot(sim, dest)
        from wmd.pilot_rules import without_images
        publish(dest / 'initial-nonimage-state.json', without_images(state))
        original = dest / 'initial-private-state.json'; zipped = original.with_suffix('.json.gz')
        raw_hash, raw_size = sha256_file(original), original.stat().st_size
        with original.open('rb') as src, zipped.open('xb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=1, mtime=0) as dst:
            import shutil
            shutil.copyfileobj(src, dst)
        original.unlink()
        files = {p.name: {'sha256': sha256_file(p), 'bytes': p.stat().st_size} for p in dest.iterdir()}
        files[zipped.name].update(uncompressed_sha256=raw_hash, uncompressed_bytes=raw_size)
        storage += sum(f['bytes'] for f in files.values())
        if storage > 12884901888 // 48:
            raise RuntimeError('Finite branch reference storage cap reached')
        row = {'episode_action_index': report['actions_executed'], 'files': files, 'legal_hashes': state['legal_hashes']}
        report['references'][name] = row
        return row

    def image_delta(name):
        old, _ = read_bundle(ROOT / 'observations' / name); obs = sim.observe()
        d = {k: np.abs(obs[k].astype(np.int16)-old[k].astype(np.int16)) for k in IMAGES}
        return {'max_abs': max(int(v.max()) for v in d.values()),
                'changed_channels': sum(int(np.count_nonzero(v)) for v in d.values()),
                'proprio_exact': all(np.array_equal(obs[k], old[k]) for k in KEYS if k not in IMAGES),
                'views_distinct': all(not np.array_equal(obs[a], obs[b]) for i, a in enumerate(IMAGES) for b in IMAGES[i+1:])}

    def execute(action, kind, trace, task):
        nonlocal success
        result = sim.step(action)
        if result['actual_action'] != [float(x) for x in action]+[0.,0.,0.,0.,-1.]:
            raise ValueError('Adapter changed command')
        report['actions_executed'] += 1
        row = {k: result[k] for k in ['actual_action', 'step', 'sim_time', 'reward', 'done', 'success']}
        row.update(episode_action_index=report['actions_executed'], command_kind=kind)
        trace.write(json.dumps(row, allow_nan=False)+'\n'); trace.flush()
        task.write(json.dumps(task_row(), allow_nan=False)+'\n'); task.flush()
        success = bool(result['success'])
        if result['done'] and not success:
            raise RuntimeError('Unexpected termination without success')
        return row

    try:
        sim.reset(seed)
        if sim.env.control_freq != 20 or sim.env.action_dim != 12 or sim.env.get_ep_meta()['lang'] != INSTRUCTION:
            raise ValueError('Task runtime contract changed')
        report.update(initial_time=float(sim.env.sim.data.time), initial_step=int(sim.env.timestep))
        initial = observation(); report['initial'] = initial
        capture('initial'); initial_delta = image_delta(prefix['initial_observation'])
        with (OUT / 'steps.jsonl').open('x') as trace, (OUT / 'task-trace.jsonl').open('x') as task:
            task.write(json.dumps(task_row(), allow_nan=False)+'\n'); task.flush()
            for a in actions:
                execute(a, 'prefix', trace, task)
                if success:
                    break
            current = observation(); report['decision'] = current; capture('decision')
            decision_delta = image_delta(prefix['decision_observation']) if report['actions_executed'] == 96 else None
            publish(ROOT / 'replies/ready.json', {'status': 'ready', **current,
                    'initial_observation': initial['observation'], 'initial_observation_manifest': initial['observation_manifest'],
                    'initial_image_comparison': initial_delta, 'image_comparison': decision_delta,
                    'total_actions': report['actions_executed'], 'success': success, 'terminal': success,
                    'initial_time': report['initial_time'], 'initial_step': report['initial_step']})
            for i in range(1, 35):
                response = ROOT / 'replies' / f'{i:06d}.json'
                try:
                    cmd = receive(ROOT / 'control' / f'{i:06d}.json', timeout=700)
                    if cmd == {'kind': 'stop'}:
                        report.update(completed=success or report['actions_executed'] == 600,
                                      success=success if success or report['actions_executed'] == 600 else None)
                        capture('terminal')
                        publish(response, {'status': 'stopped', 'total_actions': report['actions_executed']})
                        return
                    if success:
                        raise ValueError('No commands after first success')
                    n, source = step_contract(cmd, report['actions_executed'], first_done, arm,
                                              current['observation_manifest']['digest'], prefix['decision_input_digest'])
                    name = label(cmd['candidate']); data, manifest = read_candidate(ROOT / 'candidates' / name, source)
                    if manifest['seed'] != (stream if first_done else candidate_seed):
                        raise ValueError('Candidate/continuation seed mismatch')
                    rows = []
                    for action in data['actions'][:n]:
                        rows.append(execute(action, 'continuation' if first_done else 'candidate', trace, task))
                        if success:
                            break
                    current = observation()
                    receipt = {'status': 'stepped', **current, 'candidate': name, 'candidate_digest': manifest['digest'],
                               'requested_steps': n, 'steps_executed': len(rows), 'steps': rows,
                               'total_actions': report['actions_executed'], 'success': success,
                               'terminal': success or report['actions_executed'] == 600}
                    if not first_done:
                        capture('afterfirst')
                        if arm == 'full32' and len(rows) == 32:
                            report['nominal32_receipt'] = receipt
                        first_done = True
                    report['chunks'].append(receipt); publish(response, receipt)
                except Exception as exc:
                    publish(response, {'status': 'error', 'error': repr(exc)}); raise
    finally:
        sim.close(); report.update(seconds=time.monotonic()-start, reference_storage_bytes=storage)
        publish(OUT / 'episode.json', report)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('role', choices=['model', 'simulator'])
    p.add_argument('--seed', type=int, choices=[218,219,220,221])
    p.add_argument('--session'); p.add_argument('--arm', choices=['full32','feedback16'])
    p.add_argument('--candidate-seed', type=int, choices=[195,196,197])
    p.add_argument('--stream', type=int, choices=[195,196,197])
    a = p.parse_args()
    if a.role == 'model':
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison_bank_2026-11-05'))
        from worker import model_worker
        model_worker()
    else:
        if a.arm == 'feedback16' and a.candidate_seed != 195:
            raise ValueError('Only original195 feedback controls allocated')
        simulator_worker(a.seed, label(a.session), a.arm, a.candidate_seed, a.stream)


if __name__ == '__main__':
    main()
