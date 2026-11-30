"""Independently check each trace, then compare the two-by-two evidence cells."""
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/'outputs/grasp_channels_2026-11-22'
ARCHIVE = ROOT/'outputs/wrong_choice_2026-11-22'
PLANS = (195,196,197)
SEEDS = (405,406,407)
# (cameras, robot state). "peer" always denotes the other actual endpoint.
CONDITIONS = {
    'bridge': ('bridge','bridge'),
    'camera_only': ('actual','bridge'),
    'state_only': ('bridge','actual'),
    'actual': ('actual','actual'),
    'exchange_camera': ('peer','actual'),
    'exchange_state': ('actual','peer'),
    'exchange_both': ('peer','peer'),
}


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archived_tensor(plan, seed, condition, field):
    tag = f'{plan}-joint-r{seed-405}-{condition}.npz'
    with np.load(ARCHIVE/'result'/tag, allow_pickle=False) as trace:
        return trace[field]


def audit():
    assert all(sha(BASE/name)==h for name,h in read(BASE/'freeze.json').items())
    records = read(BASE/'result/completed.json')
    prior = {r['tag']:r for r in read(ARCHIVE/'result/completed.json')}
    values = {}
    anchor_count = 0
    for row in records:
        plan, seed, condition = row['plan'], row['seed'], row['condition']
        key = condition, seed, plan
        assert key not in values and seed in SEEDS and plan in PLANS
        assert row == read(BASE/'result'/(row['tag']+'.json'))
        camera, state = CONDITIONS[condition]
        reference = archived_tensor(plan,seed,'bridge','input')
        for index, source in [(slice(7,10),camera), (slice(6,7),state)]:
            source_plan = {195:197,197:195}[plan] if source=='peer' else plan
            source_type = 'actual' if source=='peer' else source
            reference[:,:,index] = archived_tensor(source_plan,seed,source_type,'input')[:,:,index]
        with np.load(BASE/'result'/(row['tag']+'.npz'), allow_pickle=False) as trace:
            np.testing.assert_array_equal(trace['input'], reference)
            output = trace['output']
            np.testing.assert_array_equal(output[:,:,:10],reference[:,:,:10])
            assert np.isfinite(output).all()
            value = float(np.clip((1 + np.mean(output[0,:,10],dtype=float))/2,0,1))
            assert abs(value-row['value']) < 1e-6
            if condition in ('bridge','actual'):
                np.testing.assert_array_equal(output,archived_tensor(plan,seed,condition,'output'))
                assert prior[f'{plan}-joint-r{seed-405}-{condition}']['value'] == row['value']
                anchor_count += 1
        values[key] = row['value']
    assert anchor_count == 18 and len(values)==54
    for name in ('exchange_camera','exchange_state','exchange_both'):
        for seed in SEEDS:
            assert (name,seed,196) not in values
            values[name,seed,196] = values['actual',seed,196]
    assert set(values) == {(c,s,p) for c in CONDITIONS for s in SEEDS for p in PLANS}
    return values


def summarize(values):
    cells = {}
    for condition in CONDITIONS:
        by_seed = []
        for seed in SEEDS:
            scores = {p: values[condition,seed,p] for p in PLANS}
            by_seed.append(dict(seed=seed, scores=scores, winner=max(PLANS,key=scores.get),
                                gap_197_minus_195=scores[197]-scores[195]))
        means = {p:float(np.mean([row['scores'][p] for row in by_seed])) for p in PLANS}
        cells[condition] = dict(by_seed=by_seed, means=means, winner=max(PLANS,key=means.get),
                                gap_197_minus_195=means[197]-means[195])
    def effects(gaps):
        b,i,s,a = [gaps[k] for k in ('bridge','camera_only','state_only','actual')]
        return dict(cameras_with_predicted_state=i-b, cameras_with_recorded_state=a-s,
                    state_with_predicted_cameras=s-b, state_with_recorded_cameras=a-i,
                    interaction=a-i-s+b, total_gap_change=a-b)
    per_seed = [dict(seed=seed,**effects({c:values[c,seed,197]-values[c,seed,195] for c in CONDITIONS})) for seed in SEEDS]
    mean_effects = effects({c:row['gap_197_minus_195'] for c,row in cells.items()})
    return dict(four_cell_and_identity_checks=cells, gap_effects=mean_effects, effects_by_seed=per_seed,
                exact_anchor_outputs=18, audited_value_calls=54, reused_third_plan_identity_checks=9,
                source_job=read(BASE/'job-result.json'), new_task_trials=0, new_forecasts=0)


if __name__=='__main__':
    summary=summarize(audit())
    (HERE/'results.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    for name,row in summary['four_cell_and_identity_checks'].items():
        print(name,row['winner'],round(row['gap_197_minus_195'],8),[x['winner'] for x in row['by_seed']])
    print(summary['gap_effects'])
