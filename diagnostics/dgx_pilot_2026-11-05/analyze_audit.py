"""Compare the six completed fresh-process audits before competence outcomes."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.assets import sha256_file
from wmd.pilot_exchange import publish
from wmd.pilot_rules import without_images, require_observation_origin
from wmd.observation_bundle import IMAGES, KEYS


def arrays(path):
    with np.load(path, allow_pickle=False) as data:
        return {k: data[k] for k in data.files}


def compare(a, b):
    assert a.keys() == b.keys()
    return {k: {'exact': bool(np.array_equal(a[k], b[k])),
                'max_abs': float(np.abs(a[k].astype(float) - b[k].astype(float)).max()) if a[k].size else 0.,
                'changed_elements': int(np.count_nonzero(a[k] != b[k]))} for k in a}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audits', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    rows, references, identities = [], {}, {}
    for seed in (195, 196, 197):
        jobs = [f'pilot-audit-{seed}-r{r}-20261105-01' for r in (0, 1)]
        paths = [args.audits / job for job in jobs]
        data = [json.loads((path / 'kitchen.json').read_text()) for path in paths]
        for path, executed in zip(paths, data):
            assert executed['seed'] == seed
            require_observation_origin(json.loads((path / 'legal-model-input/manifest.json').read_text()), seed)
        private = [json.loads((path / 'initial-private-state.json').read_text()) for path in paths]
        after = [json.loads((path / 'prefix32-private-state.json').read_text()) for path in paths]
        initial_arrays = [arrays(path / 'initial-model-input.npz') for path in paths]
        final_arrays = [arrays(path / 'prefix32-model-input.npz') for path in paths]
        initial = compare(*initial_arrays)
        final = compare(*final_arrays)
        physics = compare(*(arrays(path / 'initial-physics.npz') for path in paths))
        final_physics = compare(*(arrays(path / 'prefix32-physics.npz') for path in paths))
        checks = {
            'initial_legal_exact': all(v['exact'] for v in initial.values()),
            'postprefix_legal_exact': all(v['exact'] for v in final.values()),
            'initial_private_nonimage_exact': without_images(private[0]) == without_images(private[1]),
            'postprefix_private_nonimage_exact': without_images(after[0]) == without_images(after[1]),
            'physics_within_declared_tolerance': all(v['max_abs'] <= 1e-10 for v in [*physics.values(), *final_physics.values()]),
            'stationary_render_exact': all(v['max'] == 0 for d in data for camera in d['stationary'].values() for v in camera),
            'all_context_checks_pass': all(d[k] for d in data for k in ['context_before_gc', 'context_after_gc', 'context_after_prefix']),
            'views_distinct': all(len({x['legal_hashes'][k] for k in IMAGES}) == 3 for x in [*private, *after]),
            'motion_visible_in_every_view': all(not np.array_equal(a[k], b[k]) for a, b in zip(initial_arrays, final_arrays) for k in IMAGES),
        }
        rows.append({'environment_seed': seed, 'jobs': jobs, 'eligible': all(checks.values()),
                     'checks': checks, 'initial_legal_differences': initial, 'postprefix_legal_differences': final,
                     'initial_physics_differences': physics, 'postprefix_physics_differences': final_physics})
        references[str(seed)] = {'private': private[0], 'physics': {k: v.tolist() for k, v in arrays(paths[0] / 'initial-physics.npz').items()},
                                'observation_directory': jobs[0] + '/legal-model-input'}
        for job, path in zip(jobs, paths):
            identities[job] = {file.name: sha256_file(file) for file in path.iterdir() if file.is_file()}
            identities[job]['legal-model-input/manifest.json'] = sha256_file(path / 'legal-model-input/manifest.json')
            identities[job]['legal-model-input/observation.npz'] = sha256_file(path / 'legal-model-input/observation.npz')
    origin = next((row['environment_seed'] for row in rows if row['eligible']), None)
    publish(args.output / 'audit.json', {'scope': 'six fresh-process starts, no outcome-conditioned eligibility',
                                        'rows': rows, 'candidate_origin': origin, 'source_files': identities})
    publish(args.output / 'audit-reference.json', references)
    print(json.dumps({'candidate_origin': origin, 'eligibility': {row['environment_seed']: row['eligible'] for row in rows}}))


if __name__ == '__main__':
    main()
