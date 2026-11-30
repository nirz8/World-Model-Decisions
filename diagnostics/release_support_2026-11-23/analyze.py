"""Score the saved same-opening releases using a fixed support test and position corrections."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.mug_release_varied import PLANS, decision_delta, geometry_score
from wmd.observation_bundle import read_bundle

RULE = HERE.parent / 'wrist_regions_2026-11-23/placement_check.py'
spec = importlib.util.spec_from_file_location('previous_placement_check', RULE)
placement = importlib.util.module_from_spec(spec)
spec.loader.exec_module(placement)
COHORTS = ('opportunity', 'servo', 'varied', 'native_reach', 'replication')
TIES = ('inward30', 'here', 'lower15')
PAIRS = tuple(combinations(range(3), 2))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def history_id(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def motion_forecast(past_commands, past_hand_positions):
    requested = .05 * np.linalg.norm(past_commands[:, :3], axis=1).sum()
    traveled = np.linalg.norm(np.diff(past_hand_positions, axis=0), axis=1).sum()
    per_step = np.clip(traveled / requested, 0, 1) if requested > 0 else 1.
    fraction = 1. - (1. - per_step) ** 16
    return dict(requested_total_m=float(requested), observed_chords_m=float(traveled),
                per_step=float(per_step), fraction=float(fraction))


def branch(row, artifacts):
    directory = artifacts / row['job']
    files = {name: directory / name for name in ('steps.jsonl', 'task-trace.jsonl', 'episode.json')}
    for name, key in (('steps.jsonl', 'steps_sha256'), ('task-trace.jsonl', 'task_sha256'),
                      ('episode.json', 'episode_sha256')):
        assert sha(files[name]) == row[key], row['job']
    steps = records(files['steps.jsonl'])
    trace = records(files['task-trace.jsonl'])
    episode = json.loads(files['episode.json'].read_text())
    assert [r['episode_action_index'] for r in trace] == list(range(len(trace)))
    assert [r['episode_action_index'] for r in steps] == list(range(1, len(trace)))
    assert len(trace) > 416 and len(steps) == row['commands']
    assert not any(r['native_success'] for r in trace[:417])
    success = any(r['native_success'] for r in trace)
    assert success == row['success'] == episode['success']
    commands = [r['actual_action'] for r in steps]
    np.testing.assert_array_equal([a[6] for a in commands[384:416]], [1.] * 16 + [-1.] * 16)
    target = trace[384]['target_site_position']
    np.testing.assert_array_equal(target, trace[416]['target_site_position'])
    for t in (384, 416):
        delta = np.subtract(trace[t]['object_position'], target)
        np.testing.assert_allclose([np.linalg.norm(delta[:2]), abs(delta[2])],
            [trace[t]['target_xy_distance'], trace[t]['target_abs_z_distance']], rtol=0, atol=1e-12)
    data = dict(plan=row['plan'], job=row['job'], success=success,
                flags={t: placement.flag(trace, t) for t in (384, 416)},
                current=trace[384]['object_position'], recorded=trace[416]['object_position'],
                target=target, evidence_hashes={}, trace_sha256=row['task_sha256'])
    for t in (384, 416):
        obs = episode['observations'][str(t)]
        assert sha(directory / obs['folder'] / 'observation.npz') == obs['manifest']['sha256']
        data['evidence_hashes'][t] = dict(commands=history_id(commands[:t]), task=history_id(trace[:t + 1]),
                                         observation=obs['manifest']['digest'])
    # The servo archive added a logging field. Compare all commonly logged
    # physical fields, retaining the original per-cohort trace hash as well.
    data['common_task_hash_to_416'] = history_id([{k:v for k,v in r.items() if k != 'controller_origin_rotation'}
                                                  for r in trace[:417]])
    if 'static_geometry_score' in row:
        initial = np.add(data['current'], decision_delta(row['plan'], episode['decision_target']['outward']))
        future_score = geometry_score(data['recorded'], target)
        assert abs(geometry_score(initial, target) - row['static_geometry_score']) < 1e-12
        assert abs(future_score - row['actual416_score']) < 1e-12
        data['nominal_forecast'] = initial.tolist()
        hands = []
        for t in (368, 376, 384):
            obs, manifest = read_bundle(directory / 'observations' / str(t))
            assert manifest['digest'] == episode['observations'][str(t)]['manifest']['digest']
            hands.append(obs['robot0_eef_pos'])
        data['motion_response'] = motion_forecast(np.asarray(commands[368:384]), np.asarray(hands))
    return data


def choose_support(plans, t):
    flags = {p: d['flags'][t]['flag'] for p, d in plans.items()}
    outcomes = {p: d['success'] for p, d in plans.items()}
    winners = [p for p in TIES if flags[p] == max(flags.values())]
    pairwise = Counter()
    for p, q in combinations(PLANS, 2):
        if outcomes[p] != outcomes[q]:
            better, worse = (p, q) if outcomes[p] else (q, p)
            direction = int(flags[better]) - int(flags[worse])
            pairwise[{-1: 'reversed', 0: 'tied', 1: 'correct'}[direction]] += 1
    return dict(flags=flags, selected=winners[0], success=outcomes[winners[0]], top=winners,
                worst_top=min(outcomes[p] for p in winners), best_top=max(outcomes[p] for p in winners),
                outcome_different_pairs=dict(pairwise))


def position_checks(plans):
    original = np.array([plans[p]['nominal_forecast'] for p in PLANS])
    actual = np.array([plans[p]['recorded'] for p in PLANS])
    current = np.array([plans[p]['current'] for p in PLANS])
    error = actual - original
    shared = error.mean(axis=0)
    specific = error - shared
    fractions = [plans[p]['motion_response']['fraction'] for p in PLANS]
    assert len(set(fractions)) == 1
    response = current + fractions[0] * (original - current)
    variants = dict(original=original, persistence=current, shared_only=original + shared,
                    specific_only=original + specific, quarter=original + .25 * error,
                    half=original + .5 * error, three_quarters=original + .75 * error,
                    recorded=actual, pre_release_response=response)
    results = {}
    for name, coordinates in variants.items():
        scores = {p: geometry_score(pos, plans[p]['target']) for p, pos in zip(PLANS, coordinates)}
        top = [p for p in (TIES if name == 'persistence' else PLANS) if scores[p] == max(scores.values())]
        if name == 'persistence':
            assert len(top) == 3
        diff = coordinates - actual
        results[name] = dict(scores=scores, selected=top[0], success=plans[top[0]]['success'],
                             top=top, position_error_mm=float(1000 * np.linalg.norm(diff, axis=1).mean()),
                             action_difference_error_mm=float(1000 * np.mean(
                                 [np.linalg.norm(diff[i] - diff[j]) for i, j in PAIRS])))
    assert abs(results['shared_only']['action_difference_error_mm'] -
               results['original']['action_difference_error_mm']) < 1e-9
    assert results['specific_only']['action_difference_error_mm'] < 1e-9
    return results


def summarize_support(cases, t):
    checks = [c['support'][t] for c in cases.values()]
    pairs = Counter()
    confusion = Counter()
    for c in cases.values():
        r = c['support'][t]
        pairs.update(r['outcome_different_pairs'])
        for p, f in r['flags'].items():
            confusion[('true_' if f == c['plans'][p]['success'] else 'false_') + ('positive' if f else 'negative')] += 1
    return dict(completions=sum(r['success'] for r in checks), top_ties=sum(len(r['top']) > 1 for r in checks),
                all_three_tie=sum(len(r['top']) == 3 for r in checks), worst_top=sum(r['worst_top'] for r in checks),
                best_top=sum(r['best_top'] for r in checks), pairs=dict(pairs), branch_agreement=dict(confusion),
                rescues=[k for k,c in cases.items() if c['support'][t]['success'] and not c['plans']['inward30']['success']],
                losses=[k for k,c in cases.items() if not c['support'][t]['success'] and c['plans']['inward30']['success']])


def cohort(kind):
    name = 'mug_release_' + kind + '_2026-11-16'
    source = HERE.parent / name / 'evidence/final-report.json'
    report = json.loads(source.read_text())
    artifacts = ROOT / 'outputs' / name / 'mirror/artifacts'
    cases = defaultdict(dict)
    for row in report['rows']:
        if row['repeat'] != 0:
            continue
        key = '-'.join(str(row[k]) for k in ('origin', 'grasp') if k in row)
        assert row['plan'] not in cases[key]
        cases[key][row['plan']] = branch(row, artifacts)
    assert len(cases) == 8
    states = {}
    for key, plans in cases.items():
        assert set(plans) == set(PLANS)
        for field in ('task', 'commands', 'observation'):
            assert len({p['evidence_hashes'][384][field] for p in plans.values()}) == 1, (kind, key, field)
        c = dict(plans=plans, support={t: choose_support(plans, t) for t in (384, 416)})
        if 'nominal_forecast' in plans['here']:
            c['geometry'] = position_checks(plans)
        states[key] = c
    summary = dict(origins=len({k.split('-')[0] for k in states}), decisions=len(states),
                   inward=sum(c['plans']['inward30']['success'] for c in states.values()),
                   ceiling=sum(any(p['success'] for p in c['plans'].values()) for c in states.values()),
                   support={t:summarize_support(states,t) for t in (384,416)})
    if kind in ('varied','native_reach','replication'):
        panel = report['panel']['all_complete_origins']
        for archived, variant in (('privileged_current_geometry','original'), ('actual32_future','recorded')):
            for r in panel[archived]['choices']:
                v = states[str(r['origin'])]['geometry'][variant]
                assert (r['plan'], r['success']) == (v['selected'], v['success'])
        summary['geometry'] = {}
        for variant in next(iter(states.values()))['geometry']:
            values = [c['geometry'][variant] for c in states.values()]
            summary['geometry'][variant] = dict(completions=sum(v['success'] for v in values),
                position_error_mm=float(np.mean([v['position_error_mm'] for v in values])),
                action_difference_error_mm=float(np.mean([v['action_difference_error_mm'] for v in values])),
                changed_vs_original=[k for k,c in states.items()
                    if c['geometry'][variant]['selected'] != c['geometry']['original']['selected']],
                rescued_vs_original=[k for k,c in states.items()
                    if c['geometry'][variant]['success'] and not c['geometry']['original']['success']],
                lost_vs_original=[k for k,c in states.items()
                    if not c['geometry'][variant]['success'] and c['geometry']['original']['success']])
        assert summary['inward'] == panel['fixed_successes']['inward30'] and summary['ceiling'] == panel['ceiling_successes']
    return dict(cases=states, summary=summary, source_report_sha256=sha(source))


def main():
    result = {k: cohort(k) for k in COHORTS}
    paired = []
    for key, c in result['opportunity']['cases'].items():
        for p, a in c['plans'].items():
            b = result['servo']['cases'][key]['plans'][p]
            paired.append(dict(state=key, plan=p, same_early={field:a['evidence_hashes'][416][field] == b['evidence_hashes'][416][field]
                              for field in a['evidence_hashes'][416]}, same_support=a['flags'][416] == b['flags'][416],
                              same_shared_task_fields=a['common_task_hash_to_416'] == b['common_task_hash_to_416'],
                              literal_success=a['success'], servo_success=b['success']))
    result['withdrawal_pairs'] = paired
    result['support_rule_sha256'] = sha(RULE)
    (HERE / 'results.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
