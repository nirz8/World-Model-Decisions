"""Task-aware native CoffeeSetupMug collection; legal inputs and private traces separate."""
import argparse
import gzip
import json
from pathlib import Path
import sys
import time

from wmd.assets import sha256_file
from wmd.coffee_qualification import INSTRUCTION, request_steps
from wmd.pilot_exchange import label, publish, receive

ROOT, OUT = Path('/pilot'), Path('/outputs')


def compress_new_file(path):
    """Compress only a newly created owned file; retain original content identity."""
    before = {'uncompressed_sha256': sha256_file(path), 'uncompressed_bytes': path.stat().st_size}
    target = path.with_suffix(path.suffix + '.gz')
    with path.open('rb') as src, target.open('xb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=1, mtime=0) as dst:
        import shutil
        shutil.copyfileobj(src, dst)
    path.unlink()
    return {**before, 'file': str(target.relative_to(OUT)), 'sha256': sha256_file(target), 'bytes': target.stat().st_size}


def simulator_worker(seed, session, layout, style):
    import numpy as np
    from robocasa.utils import object_utils as OU
    from wmd.adapters.robocasa import RoboCasaSimulator
    from wmd.observation_bundle import KEYS, write_bundle
    from wmd.candidate_bundle import read_candidate
    from wmd.pilot_snapshot import pack, snapshot
    sim = RoboCasaSimulator(task='CoffeeSetupMug', layout_and_style_ids=((layout, style),))
    began = time.monotonic()
    report = {'task': 'CoffeeSetupMug', 'environment_seed': seed, 'layout': layout, 'style': style,
              'success': None, 'actions_executed': 0, 'completed': False, 'chunks': [], 'references': []}
    success = False
    storage = 0

    def task_row():
        e = sim.env
        obj = e.sim.data.body_xpos[e.obj_body_id['obj']].copy()
        quat = e.sim.data.body_xquat[e.obj_body_id['obj']].copy()
        gripper = e.sim.data.site_xpos[e.robots[0].eef_site_id['right']].copy()
        target = e.sim.data.site_xpos[e.sim.model.site_name2id(e.coffee_machine.naming_prefix + 'receptacle_place_site')].copy()
        return {'episode_action_index': report['actions_executed'], 'object_position': obj.tolist(),
                'object_quaternion_wxyz': quat.tolist(), 'gripper_site_position': gripper.tolist(),
                'target_site_position': target.tolist(), 'target_xy_distance': float(np.linalg.norm(obj[:2] - target[:2])),
                'target_abs_z_distance': float(abs(obj[2] - target[2])),
                'gripper_object_distance': float(np.linalg.norm(obj - gripper)),
                'gripper_qpos': sim.observe()['robot0_gripper_qpos'].tolist(),
                'both_finger_contact_proxy': bool(e._check_grasp(e.robots[0].gripper['right'], e.objects['obj'])),
                'counter_contact': bool(OU.check_obj_fixture_contact(e, 'obj', e.counter)),
                'coffee_machine_contact': bool(OU.check_obj_fixture_contact(e, 'obj', e.coffee_machine)),
                'native_success': bool(e._check_success())}

    def observation():
        count = report['actions_executed']
        obs = sim.observe()
        name = f'{session}-obs{count:04d}'
        m = write_bundle(ROOT / 'observations' / name, {k: obs[k] for k in KEYS}, sim.env.get_ep_meta()['lang'],
                         {'task': sim.task, 'layout': layout, 'style': style, 'seed': seed,
                          'boundary': 'initial' if count == 0 else f'after{count}', 'settling_steps': 10})
        return {'observation': name, 'observation_manifest': m}

    def capture():
        nonlocal storage
        count = report['actions_executed']
        dest = OUT / 'references' / f'after{count:04d}'
        dest.mkdir(parents=True, exist_ok=False)
        state = snapshot(sim, dest)
        compressed = compress_new_file(dest / 'initial-private-state.json')
        files = [compressed]
        for name in ['initial-physics.json', 'initial-physics.npz']:
            p = dest / name
            files.append({'file': str(p.relative_to(OUT)), 'sha256': sha256_file(p), 'bytes': p.stat().st_size})
        storage += sum(f['bytes'] for f in files)
        if storage > 12884901888 // 8 or len(report['references']) >= 39:
            raise RuntimeError('Finite reference-state storage/boundary cap reached')
        row = {'episode_action_index': count, 'files': files, 'legal_hashes': state['legal_hashes']}
        report['references'].append(row)
        publish(dest / 'manifest.json', row)
        return row

    try:
        sim.reset(seed)
        e = sim.env
        if (e.control_freq != 20 or e.action_dim != 12 or e.get_ep_meta()['lang'] != INSTRUCTION or
                e._check_success() or e.behavior != 'counter_to_machine'):
            raise ValueError('Task preflight failed before inference')
        report.update(initial_time=float(e.sim.data.time), initial_step=int(e.timestep),
                      episode_metadata=pack(e.get_ep_meta()),
                      private_diagnostic_definition='both fingerpad groups contact object; proxy only, no stability claim')
        xml = OUT / 'scene.xml'
        xml.write_text(e.sim.model.get_xml())
        report['scene'] = compress_new_file(xml)
        current = observation()
        ref = capture()
        with (OUT / 'steps.jsonl').open('x') as trace, (OUT / 'task-trace.jsonl').open('x') as task:
            task.write(json.dumps(task_row(), allow_nan=False) + '\n'); task.flush()
            publish(ROOT / 'replies/ready.json', {'status': 'ready', **current, 'total_actions': 0,
                                                'success': False, 'terminal': False, 'reference': ref,
                                                'initial_time': report['initial_time'], 'initial_step': report['initial_step']})
            for index in range(1, 41):
                response = ROOT / 'replies' / f'{index:06d}.json'
                try:
                    cmd = receive(ROOT / 'control' / f'{index:06d}.json', timeout=700)
                    if cmd == {'kind': 'stop'}:
                        report.update(completed=success or report['actions_executed'] == 600,
                                      success=success if success or report['actions_executed'] == 600 else None)
                        publish(response, {'status': 'stopped', 'total_actions': report['actions_executed']})
                        return
                    if (set(cmd) != {'kind', 'candidate', 'current_input_digest', 'steps'} or cmd['kind'] != 'step' or
                            success or report['actions_executed'] >= 96 or cmd['steps'] != request_steps(report['actions_executed']) or
                            cmd['current_input_digest'] != current['observation_manifest']['digest']):
                        raise ValueError('Noncurrent or out-of-budget execution request')
                    name = label(cmd['candidate'])
                    arrays, m = read_candidate(ROOT / 'candidates' / name, cmd['current_input_digest'])
                    if m['seed'] != 195:
                        raise ValueError('Policy stream differs')
                    rows = []
                    for action in arrays['actions'][:cmd['steps']]:
                        result = sim.step(action)
                        if result['actual_action'] != [float(v) for v in action] + [0., 0., 0., 0., -1.]:
                            raise ValueError('Requested/actual command mismatch')
                        report['actions_executed'] += 1
                        row = {k: result[k] for k in ['actual_action', 'step', 'sim_time', 'reward', 'done', 'success']}
                        row['episode_action_index'] = report['actions_executed']
                        trace.write(json.dumps(row, allow_nan=False) + '\n'); trace.flush()
                        task.write(json.dumps(task_row(), allow_nan=False) + '\n'); task.flush()
                        rows.append(row)
                        if result['success']:
                            success = True
                            break
                        if result['done']:
                            raise RuntimeError('Unexpected native termination')
                    current = observation()
                    ref = capture()
                    receipt = {'status': 'stepped', **current, 'candidate': name, 'candidate_digest': m['digest'],
                               'requested_steps': cmd['steps'], 'steps_executed': len(rows), 'steps': rows,
                               'total_actions': report['actions_executed'], 'success': success,
                               'terminal': success or report['actions_executed'] == 600, 'reference': ref}
                    report['chunks'].append(receipt)
                    publish(response, receipt)
                except Exception as exc:
                    publish(response, {'status': 'error', 'error': repr(exc)})
                    raise
    finally:
        sim.close()
        report.update(seconds=time.monotonic() - began, reference_storage_bytes=storage)
        publish(OUT / 'episode.json', report)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('role', choices=['model', 'simulator'])
    p.add_argument('--seed', type=int, choices=range(218, 222))
    p.add_argument('--session')
    p.add_argument('--layout', type=int, choices=[1, 2])
    p.add_argument('--style', type=int, choices=[1, 2])
    a = p.parse_args()
    if a.role == 'model':
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison_bank_2026-11-05'))
        from worker import model_worker
        model_worker()
    else:
        expected = 1
        if (a.layout, a.style) != (expected, expected):
            raise ValueError('Frozen scene differs')
        simulator_worker(a.seed, label(a.session), a.layout, a.style)


if __name__ == '__main__':
    main()
