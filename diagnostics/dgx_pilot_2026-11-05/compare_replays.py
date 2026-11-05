"""Locate replay observation/prediction divergence without accepting a tolerance."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.observation_bundle import IMAGES, read_bundle
from wmd.candidate_bundle import read_candidate
from wmd.pilot_exchange import publish


def difference(a, b):
    return {k: {'exact': bool(np.array_equal(a[k], b[k])),
                'max_abs': float(np.abs(a[k].astype(float) - b[k].astype(float)).max()),
                'changed_elements': int(np.count_nonzero(a[k] != b[k]))} for k in a}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    requests = {}
    for path in (args.run / 'branches/model-control').glob('*.json'):
        request = json.loads(path.read_text())
        if request['kind'] == 'generate':
            requests[request['observation']] = request['candidate']
    report = {'scope': 'Exact comparisons of recorded legal observations and predictions; no new GPU run or relaxed criterion',
              'replays': {}, 'population_equivalence_established': False}
    for seed in (195, 196):
        frames = [{int(path.name.rsplit('obs', 1)[1]): path
                   for path in (args.run / 'observations').glob(f'cand{seed}-r{repeat}-obs*')} for repeat in (0, 1)]
        shared = sorted(frames[0].keys() & frames[1].keys())
        row = {'recorded_action_boundaries': [sorted(x) for x in frames], 'shared_boundaries_compared': len(shared),
               'exact_legal_observation_pairs': 0, 'first_observation_difference': None,
               'nominal32_observations_exact': None, 'equal_input_prediction_pairs': 0,
               'equal_input_prediction_nonexact_pairs': [], 'first_prediction_difference': None}
        for step in shared:
            left, lm = read_bundle(frames[0][step])
            right, rm = read_bundle(frames[1][step])
            delta = difference(left, right)
            exact = all(d['exact'] for d in delta.values())
            row['exact_legal_observation_pairs'] += int(exact)
            if step == 32:
                row['nominal32_observations_exact'] = exact
            if not exact and row['first_observation_difference'] is None:
                row['first_observation_difference'] = {'after_actions': step, 'fields': delta}
            if all(path.name in requests for path in (frames[0][step], frames[1][step])):
                a, am = read_candidate(args.run / 'candidates' / requests[frames[0][step].name], lm['digest'])
                b, bm = read_candidate(args.run / 'candidates' / requests[frames[1][step].name], rm['digest'])
                predicted = difference(a, b)
                prediction_exact = all(d['exact'] for d in predicted.values()) and am['value'] == bm['value']
                if exact:
                    row['equal_input_prediction_pairs'] += 1
                    if not prediction_exact:
                        row['equal_input_prediction_nonexact_pairs'].append(step)
                if not prediction_exact and row['first_prediction_difference'] is None:
                    row['first_prediction_difference'] = {'after_actions': step, 'inputs_exact': exact,
                                                          'fields': predicted, 'value_abs_difference': abs(am['value'] - bm['value'])}
        report['replays'][str(seed)] = row
    views = []
    for path in (args.run / 'observations').iterdir():
        obs, _ = read_bundle(path)
        # Detect the previously observed three-view collapse; this does not
        # establish every possible rendering-health property.
        views.append(not any(np.array_equal(obs[a], obs[b]) for i, a in enumerate(IMAGES) for b in IMAGES[i + 1:]))
    report['exported_observations_checked'] = len(views)
    report['all_exported_three_view_sets_distinct'] = all(views)
    publish(args.output, report)
    print(json.dumps({seed: {k: row[k] for k in ['shared_boundaries_compared', 'exact_legal_observation_pairs',
                                                'nominal32_observations_exact', 'equal_input_prediction_nonexact_pairs',
                                                'first_observation_difference']}
                      for seed, row in report['replays'].items()}))


if __name__ == '__main__':
    main()
