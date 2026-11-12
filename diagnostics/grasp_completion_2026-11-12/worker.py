"""Exact frozen grasp replay to192, then legal-input native Cosmos continuation."""
import argparse
import gzip
import json
from pathlib import Path
import sys
import time

from wmd.assets import sha256_file
from wmd.coffee_qualification import INSTRUCTION
from wmd.grasp_completion import validate_command,ORIGINS,PLANS,STREAMS
from wmd.comparison import admit_start
from wmd.grasp_approaches import validate_prefix
from wmd.pilot_exchange import label, publish, receive

ROOT, OUT, INPUT = Path('/pilot'), Path('/outputs'), Path('/calibration')


def simulator_worker(seed, session, plan, stream):
    import numpy as np
    from robocasa.utils import object_utils as OU
    from wmd.adapters.robocasa import RoboCasaSimulator
    from wmd.observation_bundle import IMAGES, KEYS, read_bundle, write_bundle
    from wmd.candidate_bundle import read_candidate
    from wmd.pilot_snapshot import snapshot
    prefix = json.loads((INPUT / 'prefixes' / f'origin{seed}.json').read_text())
    cfg=json.loads((INPUT/'protocol.json').read_text())
    folder=INPUT/'recorded'/f'e{seed}-{plan}'
    recording=json.loads((folder/'manifest.json').read_text())
    assert recording['origin']==seed and recording['plan']==plan and recording['command_count']==96
    assert sha256_file(folder/'commands.npz')==recording['commands_sha256']
    with np.load(folder/'commands.npz',allow_pickle=False) as z:recorded=z['actions'].copy()
    assert recorded.shape==(96,7) and np.isfinite(recorded).all()
    actions = validate_prefix(prefix, seed)
    sim = RoboCasaSimulator(task='CoffeeSetupMug')
    report = {'origin': seed, 'plan': plan, 'continuation_seed': stream,
              'actions_executed': 0, 'success': None, 'completed': False, 'chunks': [], 'references': {},
              'handoff':None,'privileged_grasp_proposer':True,'model_input_scope':'legal RGB/proprio only'}
    start = time.monotonic()
    success, storage = False, 0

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
        if storage > cfg['reference_storage_maximum_bytes'] //36:
            raise RuntimeError('Finite branch reference storage cap reached')
        row = {'episode_action_index': report['actions_executed'], 'files': files, 'legal_hashes': state['legal_hashes']}
        report['references'][name] = row
        return row

    def image_delta(name):
        old, _ = read_bundle(INPUT / 'observations' / name); obs = sim.observe()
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

    def state(path):
        with gzip.open(path/'initial-private-state.json.gz','rt') as f:private=json.load(f)
        return private,json.loads((path/'initial-physics.json').read_text())
    def admission(name,reference,obs):
        check=admit_start(*state(reference),*state(OUT/name),image_delta(obs),cfg)
        report.setdefault('admissions',{})[name]=check
        assert check['development_admitted'],'Replay admission failed'

    try:
        sim.reset(seed)
        if sim.env.control_freq != 20 or sim.env.action_dim != 12 or sim.env.get_ep_meta()['lang'] != INSTRUCTION:
            raise ValueError('Task runtime contract changed')
        report.update(initial_time=float(sim.env.sim.data.time), initial_step=int(sim.env.timestep))
        initial = observation(); report['initial'] = initial
        capture('initial');admission('initial',INPUT/'references'/f'origin{seed}'/'initial',prefix['initial_observation'])
        with (OUT / 'steps.jsonl').open('x') as trace, (OUT / 'task-trace.jsonl').open('x') as task:
            task.write(json.dumps(task_row(), allow_nan=False)+'\n'); task.flush()
            for a in actions:
                execute(a, 'prefix', trace, task)
                if success:
                    break
            current = observation(); report['decision'] = current; capture('decision')
            assert report['actions_executed']==96 and not success
            admission('decision',INPUT/'references'/f'origin{seed}'/'decision',prefix['decision_observation'])
            for a in recorded:
                execute(a,'recorded_grasp',trace,task)
                if success:break
            current=observation();report['handoff']=current;capture('aftergrasp')
            if not success:
                endpoint=json.loads((INPUT/'endpoints'/f'e{seed}-{plan}'/'endpoint.json').read_text())
                assert report['actions_executed']==192
                admission('aftergrasp',INPUT/'endpoints'/f'e{seed}-{plan}'/'state',endpoint['observation'])
            publish(ROOT/'replies/ready.json',{'status':'ready',**current,
                'total_actions':report['actions_executed'],'success':success,'terminal':success,
                'admissions':report['admissions']})
            for i in range(1, 28):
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
                    source=current['observation_manifest']['digest']
                    n=validate_command(cmd,report['actions_executed'],source)
                    name=label(cmd['candidate']);data,manifest=read_candidate(ROOT/'candidates'/name,source)
                    if manifest['seed']!=stream:raise ValueError('Continuation seed mismatch')
                    rows = []
                    for action in data['actions'][:n]:
                        rows.append(execute(action,'continuation',trace,task))
                        if success:
                            break
                    current = observation()
                    receipt = {'status': 'stepped', **current, 'candidate': name, 'candidate_digest': manifest['digest'],
                               'requested_steps': n, 'steps_executed': len(rows), 'steps': rows,
                               'total_actions': report['actions_executed'], 'success': success,
                               'terminal': success or report['actions_executed'] == 600}
                    report['chunks'].append(receipt); publish(response, receipt)
                except Exception as exc:
                    publish(response, {'status': 'error', 'error': repr(exc)}); raise
    finally:
        sim.close(); report.update(seconds=time.monotonic()-start, reference_storage_bytes=storage)
        publish(OUT / 'episode.json', report)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed',type=int,choices=ORIGINS,required=True)
    p.add_argument('--session',required=True);p.add_argument('--plan',choices=PLANS,required=True)
    p.add_argument('--stream',type=int,choices=STREAMS,required=True);a=p.parse_args()
    simulator_worker(a.seed,label(a.session),a.plan,a.stream)

if __name__=='__main__':main()
