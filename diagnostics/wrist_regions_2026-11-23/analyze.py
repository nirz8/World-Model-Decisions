"""Audit the wrist interventions and compare their scores against saved physical outcomes."""
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'outputs' / HERE.name
INPUT = BASE / 'input'
OLD = ROOT / 'outputs/grasp_views_2026-11-22'
spec = importlib.util.spec_from_file_location('previous_view_audit', HERE.parent / OLD.name / 'analyze.py')
views = importlib.util.module_from_spec(spec)
spec.loader.exec_module(views)
PLANS, SEEDS = views.PLANS, views.SEEDS
REGIONS = ('upper', 'middle', 'lower')
WRIST = 'future_wrist_image'


def read_sources():
    predicted = {p: views.load(INPUT / str(p) / 'candidate.npz') for p in PLANS}
    recorded = {p: views.load(INPUT / f'{p}-actual.npz') for p in PLANS}
    return predicted, recorded


def pixels_for(predicted, recorded, family, mask, plan):
    """Construct donor fractions independently, one band or transition at each row."""
    first = predicted[plan][WRIST] if family == 'correct' else recorded[plan][WRIST]
    second = recorded[plan if family == 'correct' else 392 - plan][WRIST]
    result = first.copy()
    selected = tuple(bool(mask & bit) for bit in (1, 2, 4))
    for y in range(224):
        if 67 <= y < 83 or 141 <= y < 157:
            start, band = (67, 0) if y < 83 else (141, 1)
            fraction = (y - start + 0.5) / 16
            alpha = (1 - fraction) * selected[band] + fraction * selected[band + 1]
        else:
            alpha = selected[0 if y < 75 else 1 if y < 149 else 2]
        delta = second[y].astype(float) - first[y]
        result[y] = first[y] + np.floor(alpha * delta + 0.5)
    return result


def audit(predicted, recorded):
    for name, expected in views.read(BASE / 'freeze.json').items():
        assert hashlib.sha256((BASE / name).read_bytes()).hexdigest() == expected
    refs = {p: np.load(INPUT / f'{p}-actual.npy') for p in PLANS}
    anchors = views.read(INPUT / 'region_controls.json')
    verified = set()
    table, errors = {}, {}
    for gpu in (2, 3):
        assert views.read(BASE / f'job-{gpu}.json')['state'] == 'succeeded'
        out = BASE / f'result-{gpu}'
        assert len(views.read(out / 'admission.json')) == 3
        rows = views.read(out / 'completed.json')
        assert len(rows) == 57
        for plan in (196, {2: 195, 3: 197}[gpu]):
            name = f'context-{plan}.npz'
            video = views.load(out / name)['video']
            np.testing.assert_array_equal(video, views.load(OLD / f'result-{gpu}' / name)['video'])
            for family, mask in sorted({(r['family'], r['mask']) for r in rows if r['plan'] == plan}):
                pixels = pixels_for(predicted, recorded, family, mask, plan)
                truth = recorded[plan][WRIST]
                if family == 'correct':
                    errors[mask, plan] = float(np.abs(pixels.astype(float) - truth).mean() / 255)
                # All three endpoint cameras come from this specified pixel dictionary.
                # Reuse the previously audited BF16 video layout, independently of the worker.
                sources = {plan: {**recorded[plan], WRIST: pixels}}
                digest = views.reconstruct_video(plan, 7, 'subset', video, {}, sources)
                prefix = f'{family}-{mask}-{plan}'
                artifact = views.load(out / (prefix + '.npz'))
                latent = artifact['input']
                expected = refs[plan].copy()
                expected[:, :, 7:10] = artifact['encoded_cameras']
                np.testing.assert_array_equal(latent, expected)
                assert np.isfinite(latent).all()
                repeats = [r for r in rows if r['plan'] == plan and r['family'] == family and r['mask'] == mask]
                assert sorted(r['seed'] for r in repeats) == list(SEEDS)
                for r in repeats:
                    seed = r['seed']
                    tag = f'{prefix}-{seed}'
                    assert r['video_sha256'] == digest and r['tag'] == tag and r['input_file'] == prefix + '.npz'
                    assert views.read(out / (tag + '.json')) == r
                    frame = views.load(out / (tag + '.npz'))['value_frame']
                    assert np.isfinite(frame).all() and abs((frame.mean(dtype=float) + 1) / 2 - r['value']) < 1e-6
                    table[family, mask, plan, seed] = r['value']
                    if tag in anchors:
                        full = np.concatenate((latent[:, :, :10], frame[:, :, None]), axis=2)
                        assert anchors[tag] == dict(value=r['value'], output=views.digest(full))
                        verified.add(tag)
    assert len(table) == 114 and len(verified) == 24 and verified == set(anchors)
    for plan in PLANS:
        for seed in SEEDS:
            table['exchange', 0, plan, seed] = table['correct', 7, plan, seed]
    for mask, seed in itertools.product(range(1, 8), SEEDS):
        table['exchange', mask, 196, seed] = table['correct', 7, 196, seed]
    assert set(table) == set(itertools.product(('correct', 'exchange'), range(8), PLANS, SEEDS))
    for plan in PLANS:
        assert errors[7, plan] == 0
        for mask, bit in itertools.product(range(7), (1, 2, 4)):
            if not mask & bit:
                assert errors[mask | bit, plan] < errors[mask, plan]
    return table, errors


def outcomes_at_other_starts():
    """Join only plans with a common 192-command handoff and the same continuation policy."""
    grasp = HERE.parent / 'targeted_grasp_2026-11-12/evidence/final-report.json'
    task = HERE.parent / 'grasp_completion_2026-11-12/evidence/final-report.json'
    task_rows = views.read(task)['rows']
    cells = []
    for case in views.read(grasp)['cases']:
        p, origin = case['plan'], case['origin']
        runs = [r for r in task_rows if r['plan'] == p and r['origin'] == origin]
        assert sorted(r['continuation_seed'] for r in runs) == [195, 196, 197]
        measured = case['grasp_diagnostic']
        for r in runs:
            at = r['diagnostic']
            assert at['handoff'] == 192
            assert at['handoff_last8_both_finger_contacts'] == measured['last8_contact_count']
            assert abs(at['handoff_mug_height_delta_from96_m'] - measured['mug_height_delta_from96_m']) < 1e-10
        cells.append(dict(origin=origin, plan=p, pickup=measured['held_lift_proxy'],
                          completions=sum(r['success'] for r in runs), continuations=len(runs)))
    assert len(cells) == len({(c['plan'], c['origin']) for c in cells}) == 12
    return cells


def placement_opportunity():
    """Count distinct starts where choosing rim or handle changes eventual completion."""
    source = HERE.parent / 'placement_repair_2026-11-15/evidence/analysis.json'
    rows = views.read(source)['panel']
    pairs = {}
    for row in rows:
        plan = {'body_target': 'rim', 'handle_target': 'handle'}[row['grasp']]
        cell = pairs.setdefault(row['origin'], {})
        assert plan not in cell and row['hover_gate']['repeat'] == 0
        cell[plan] = row['hover_gate']['success']
    assert len(pairs) == 4 and all(set(v) == {'rim', 'handle'} for v in pairs.values())
    return dict(by_origin=pairs, always_rim=sum(v['rim'] for v in pairs.values()),
                always_handle=sum(v['handle'] for v in pairs.values()),
                best_observed=sum(any(v.values()) for v in pairs.values()),
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())


def main():
    predicted, recorded = read_sources()
    table, errors = audit(predicted, recorded)
    results = dict(value_calls=114, exact_archive_controls=24, independent_starts_scored=1,
                   new_trials=0, score_gap='197 minus 195', jobs={g: views.read(BASE / f'job-{g}.json') for g in (2, 3)})
    for family in ('correct', 'exchange'):
        entries = {}
        for mask in range(8):
            row = views.summarize(table, family, mask)
            row.pop('views')
            row['regions'] = [name for i, name in enumerate(REGIONS) if mask & (1 << i)]
            if family == 'correct':
                row['wrist_pixel_mae_by_plan'] = {p: errors[mask, p] for p in PLANS}
                row['mean_wrist_pixel_mae'] = float(np.mean(list(row['wrist_pixel_mae_by_plan'].values())))
            entries[mask] = row
            print(family, mask, row['winner'], [r['winner'] for r in row['by_seed']],
                  round(row['gap'] * 1000, 3), round(row.get('mean_wrist_pixel_mae', 0), 5))
        results[family] = entries
    results['saved_pickup_and_completion'] = outcomes_at_other_starts()
    results['saved_placement_opportunity'] = placement_opportunity()
    (HERE / 'results.json').write_text(json.dumps(results, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
