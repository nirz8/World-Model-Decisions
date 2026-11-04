"""Compare immutable joint-output banks; report differences without post-hoc tolerances."""
import argparse
import itertools
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.candidate_bundle import read_candidate


def load_bank(path):
    report = json.loads((path / 'model-bank.json').read_text())
    samples = []
    assert [s['seed'] for s in report['samples']] == [195, 195, 196]
    for index, sample in enumerate(report['samples']):
        arrays, manifest = read_candidate(path / f'sample-{index}' / 'candidate-bundle',
                                         sample['manifest']['input_digest'])
        assert manifest == sample['manifest'], 'Bank report differs from actual candidate'
        assert manifest['seed'] == sample['seed']
        samples.append((arrays, manifest))
    assert len({m['input_digest'] for _, m in samples}) == 1
    return report, samples


def differences(left, right):
    rows = []
    for index, ((a, am), (b, bm)) in enumerate(zip(left, right)):
        assert am['input_digest'] == bm['input_digest'] and am['seed'] == bm['seed']
        fields = {}
        for key in a:
            delta = np.abs(a[key].astype(np.float64) - b[key].astype(np.float64))
            fields[key] = {'exact': bool(np.array_equal(a[key], b[key])),
                           'max_abs': float(delta.max()), 'mean_abs': float(delta.mean()),
                           'different_elements': int(np.count_nonzero(delta))}
            if key == 'actions':
                fields[key]['per_coordinate_max_abs'] = delta.max(axis=0).tolist()
                fields[key]['per_coordinate_mean_abs'] = delta.mean(axis=0).tolist()
        rows.append({'index': index, 'seed': am['seed'], 'arrays': fields,
                     'left_value': am['value'], 'right_value': bm['value'],
                     'value_abs_difference': abs(am['value'] - bm['value'])})
    lvalues = [left[i][1]['value'] for i in (0, 2)]
    rvalues = [right[i][1]['value'] for i in (0, 2)]
    # Keep ties explicit; selection uses the declared first-index tie break.
    return {'samples': rows, 'two_seed_value_order_sign':
            [int(np.sign(v[1] - v[0])) for v in (lvalues, rvalues)],
            'selected_seed': [int((195, 196)[int(np.argmax(v))]) for v in (lvalues, rvalues)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bank', action='append', required=True, help='label=/path/to/bank')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert 2 <= len(args.bank) <= 3
    banks = {}
    summaries = {}
    for item in args.bank:
        label, path = item.split('=', 1)
        assert label and label not in banks
        report, samples = load_bank(Path(path))
        banks[label] = samples
        summaries[label] = {'source': str(Path(path).resolve()),
            'input_digest': samples[0][1]['input_digest'],
            'runtime_profile': samples[0][1]['runtime_profile'],
            'load_seconds': report['load_seconds'],
            'generation_seconds': [s['seconds'] for s in report['samples']],
            'peak_allocated_bytes': [s['peak_allocated_bytes'] for s in report['samples']],
            'same_seed_arrays_exact': all(np.array_equal(samples[0][0][k], samples[1][0][k])
                                          for k in samples[0][0]),
            'same_seed_value_exact': samples[0][1]['value'] == samples[1][1]['value']}
    result = {'scope': 'One frozen observation, two seeds and one repeat; descriptive numerical comparison only',
              'practical_or_behavioral_equivalence_established': False,
              'banks': summaries,
              'comparisons': {f'{a}__vs__{b}': differences(banks[a], banks[b])
                              for a, b in itertools.combinations(banks, 2)}}
    with args.output.open('x') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    print(json.dumps({'output': str(args.output), 'comparisons': list(result['comparisons'])}))


if __name__ == '__main__':
    main()
