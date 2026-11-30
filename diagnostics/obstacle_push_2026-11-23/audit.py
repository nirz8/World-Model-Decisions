"""Check the archived commands, observations, contacts and pilot decision against the frozen design."""
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
BASE = PROJECT / 'outputs' / HERE.name
SIDES = ('left', 'right')


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hash_array(value):
    return hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest()


def audit():
    freeze = read(HERE / 'freeze.json')
    for name, sha in freeze['sources'].items():
        assert digest(PROJECT / name) == sha
    report = read(HERE / 'results.json')
    assert digest(BASE / 'sealed-camera-choices.json') == report['choice_seal_sha256']
    assert digest(BASE / 'camera-only' / 'choices.json') == report['choice_seal_sha256']
    seal = read(BASE / 'sealed-camera-choices.json')
    batch = BASE / 'pilot01'
    source = read(batch / 'source.json')
    for name in ('worker.py', 'measure.py', 'launch.py', 'slots.json'):
        assert source[name] == digest(batch / name)
    for name in ('worker.py', 'measure.py', 'launch.py', 'analyze.py', 'freeze.json', 'protocol.md'):
        assert source[name] == digest(HERE / name)
    assert read(batch / 'exitcode') == 0
    slots = read(batch / 'slots.json')
    assert slots == read(batch / 'results' / 'finished.json')
    assert len({tuple(s) for s in slots}) == len(slots) == 20
    outcomes = {}
    pose_error = []
    observed = 0
    early_centres = {}
    early_yaws = {}
    mechanisms = []
    controls = 0
    command_count = 0
    substeps = 0
    for seed, side, repeat in slots:
        out = batch / 'results' / f'{seed}-{side}-{repeat}'
        trial = read(out / 'result.json')
        steps = trial['trace']
        assert [s['t'] for s in steps] == list(range(1, 97))
        cmd = np.load(out / 'commands.npy')
        assert cmd.shape == (96,7) and np.isfinite(cmd).all()
        assert hash_array(cmd) == trial['command_sha'] and hash_array(cmd[32:]) == trial['tail_sha']
        assert np.all(cmd[:, 3:6] == 0) and np.all(cmd[:, 6] == 1)
        assert all(s['substeps'] == 25 for s in steps)
        command_count += len(steps)
        substeps += sum(s['substeps'] for s in steps)
        for t, key in ((0, 'initial'), (32, 'endpoint'), (96, 'final')):
            with np.load(out / f'obs{t}.npz') as snap:
                for k, sha in trial[key]['observation_hashes'].items():
                    assert hash_array(snap[k]) == sha
                if t == 0:
                    initial_projection = snap['projection']
                else:
                    np.testing.assert_array_equal(snap['projection'], initial_projection)
        camera = trial['endpoint']['found'][:2]
        if repeat:
            ref = batch / 'results' / f'{seed}-{side}-0'
            np.testing.assert_array_equal(cmd, np.load(ref / 'commands.npy'))
            previous = read(ref / 'result.json')
            assert all(trial[k] == previous[k] for k in ('initial','endpoint','final','trace','success'))
            controls += 1
            continue
        if all(v is not None for v in camera):
            observed += 1
            pose_error.extend(np.linalg.norm(np.asarray(camera) - trial['endpoint']['truth'], axis=1)*1000)
        post_contact = any(s['hit'] for s in steps)
        counter = all(s['on'] for s in steps)
        finish = steps[-1]['min_x'] > .105
        in_lane = abs(steps[-1]['block'][1]) < .075
        outcome = counter and finish and in_lane and not post_contact
        assert outcome == trial['success'] == report['cases'][str(seed)]['outcomes'][side]
        outcomes[seed, side] = outcome
        early_centres[seed,side] = np.mean(trial['endpoint']['truth'],axis=0)
        direction = np.diff(trial['endpoint']['truth'],axis=0)[0]
        early_yaws[seed,side] = np.rad2deg(np.arctan2(direction[1],direction[0]))
        if side == 'right':
            left = batch / 'results' / f'{seed}-left-0'
            left_cmd = np.load(left / 'commands.npy')
            assert not np.array_equal(cmd[:8], left_cmd[:8])
            np.testing.assert_array_equal(cmd[8:],left_cmd[8:])
            assert read(left / 'result.json')['initial'] == trial['initial']
        mechanisms.append(dict(seed=seed,side=side,post_contact=post_contact,
                first_post_contact=trial['first_hit'],finger_touched=any(s['push'] for s in steps),
                finish=finish,in_lane=in_lane,stayed_on_counter=counter,
                finish_margin_mm=round(1000*steps[-1]['min_x']-105,2),
                yaw_change_deg=round(yaw_change(trial),2)))
    assert observed == report['endpoint_readable']
    assert np.isclose(np.median(pose_error),report['median_landmark_mm']) if pose_error else report['median_landmark_mm'] is None
    starts = freeze['origins']
    totals = {s:sum(outcomes[i,s] for i in starts) for s in SIDES}
    for k in ('turn','straight','recorded'):
        totals[k] = sum(outcomes[i,seal[str(i)]['selectors'][k]] for i in starts)
    totals['ceiling'] = sum(any(outcomes[i,s] for s in SIDES) for i in starts)
    totals['uniform_expected'] = (totals['left']+totals['right']) / 2
    assert all(report['completions'][k] == val for k,val in totals.items())
    left_only = sum(outcomes[i,'left'] and not outcomes[i,'right'] for i in starts)
    right_only = sum(outcomes[i,'right'] and not outcomes[i,'left'] for i in starts)
    assert report['gate']['both_directions'] == (left_only >= freeze['min_left_only'] and right_only >= freeze['min_right_only'])
    baseline = max(totals[k] for k in ('turn','straight','left','right','uniform_expected'))
    assert report['gate']['two_extra'] == (totals['recorded']-baseline >= freeze['min_gain'])
    assert report['gate']['camera'] == (observed>=freeze['min_readable'] and bool(pose_error) and np.median(pose_error)<=freeze['max_median_landmark_mm'])
    assert report['advance'] == all(report['gate'].values())
    stats = dict(check='passed',trials=len(slots),replays=controls,commands=command_count,physics_substeps=substeps,
                 early_centres_apart_mm={str(i):round(1000*np.linalg.norm(early_centres[i,'left']-early_centres[i,'right']),2) for i in starts},
                 early_sideways_difference_mm={str(i):round(1000*abs(early_centres[i,'left'][1]-early_centres[i,'right'][1]),2) for i in starts},
                 early_yaw_difference_deg={str(i):round(abs((early_yaws[i,'left']-early_yaws[i,'right']+180)%360-180),2) for i in starts},
                 post_contacts=sum(t['post_contact'] for t in mechanisms),finished_over_line=sum(t['finish'] for t in mechanisms),
                 remained_in_lane=sum(t['in_lane'] for t in mechanisms),stayed_on_counter=sum(t['stayed_on_counter'] for t in mechanisms),
                 made_finger_contact=sum(t['finger_touched'] for t in mechanisms),traces=mechanisms)
    (HERE/'audit.json').write_text(json.dumps(stats,indent=2)+'\n')
    print({k:v for k,v in stats.items() if k!='traces'})


def yaw_change(trial):
    def angle(marks):
        v = np.diff(marks,axis=0)[0]
        return np.arctan2(v[1],v[0])
    delta = angle(trial['endpoint']['truth']) - angle(trial['initial']['truth'])
    return np.rad2deg(np.arctan2(np.sin(delta),np.cos(delta)))


if __name__ == '__main__':
    audit()
