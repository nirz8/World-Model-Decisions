"""Check a fixed early placement signal on eight archived trajectories."""
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def flag(rows, end):
    window = [rows[t] for t in range(end - 7, end + 1)]
    poses = np.array([r['object_position'] for r in window])
    span = float(np.linalg.norm(poses[:, None] - poses[None, :], axis=2).max())
    r = window[-1]
    ready = (r['target_xy_distance'] < .04 and r['target_abs_z_distance'] < .1 and
             r['coffee_machine_contact'] and not r['counter_contact'] and
             not r['both_finger_contact_proxy'] and span <= .002)
    return dict(flag=bool(ready), xy_m=r['target_xy_distance'], abs_z_m=r['target_abs_z_distance'],
                machine_contact=r['coffee_machine_contact'], counter_contact=r['counter_contact'],
                both_fingers=r['both_finger_contact_proxy'], position_span_m=span)


def main():
    panel = json.loads((HERE.parent / 'placement_repair_2026-11-15/evidence/analysis.json').read_text())['panel']
    data = {}
    for r in panel:
        grasp = {'body_target': 'rim', 'handle_target': 'handle'}[r['grasp']]
        job = r['hover_gate']['job']
        path = ROOT / 'outputs/placement_release_2026-11-15/mirror/artifacts' / job / 'task-trace.jsonl'
        trace = [json.loads(s) for s in path.read_text().splitlines()]
        rows = {s['episode_action_index']: s for s in trace}
        assert len(rows) == len(trace) and not any(s['native_success'] for k, s in rows.items() if k <= 416)
        outcome = any(s['native_success'] for s in trace)
        assert outcome == r['hover_gate']['success']
        # The first command follows the step-384 observation. The seventh element
        # is the gripper command, followed by additional simulator action fields.
        step_file = path.with_name('steps.jsonl')
        command_file = path.with_name('commands.npz')
        command = next(s for s in map(json.loads, step_file.read_text().splitlines())
                       if s['episode_action_index'] == 385)
        with np.load(command_file) as saved:
            np.testing.assert_array_equal(command['actual_action'][:7], saved['actions'][384 - 192])
        gripper = command['actual_action'][6]
        assert gripper in (-1., 1.) and (gripper == -1.) == (command['phase'] == 'open')
        data.setdefault(r['origin'], {})[grasp] = dict(completed=outcome, source_job=job,
            trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            command_sha256=hashlib.sha256(command_file.read_bytes()).hexdigest(),
            first_release_phase_gripper_command=gripper,
            windows={t: flag(rows, t) for t in (384, 416)})
    summary = {}
    for t in (384, 416, 'first_command_open'):
        selected = {}
        for origin, pair in data.items():
            if t == 'first_command_open':
                flags = {g: v['first_release_phase_gripper_command'] == -1 for g, v in pair.items()}
            else:
                flags = {g: v['windows'][t]['flag'] for g, v in pair.items()}
            assert len(flags) == 2
            tie = len(set(flags.values())) == 1
            choice = 'handle' if tie else max(flags, key=flags.get)
            selected[origin] = dict(flags=flags, tied=tie, choice=choice, completed=pair[choice]['completed'])
        summary[t] = dict(origins=selected, ties=sum(x['tied'] for x in selected.values()),
                          completions=sum(x['completed'] for x in selected.values()))
    result = dict(trajectories=data, summary=summary)
    (HERE / 'placement-results.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
