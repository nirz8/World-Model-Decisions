"""CPU-only validity and continuation rules for the frozen development pilot."""
import math


def require_observation_origin(manifest, seed):
    expected = {'task': 'TurnOffMicrowave', 'layout': 1, 'style': 1, 'seed': seed,
                'boundary': 'initial', 'settling_steps': 10}
    if manifest['provenance'] != expected:
        raise ValueError('Initial observation metadata differs from the executed environment seed')


def without_images(obj):
    if isinstance(obj, dict):
        return {k: without_images(v) for k, v in obj.items() if 'image' not in k}
    if isinstance(obj, list):
        return [without_images(v) for v in obj]
    return obj


def max_numeric_difference(left, right):
    if isinstance(left, dict) and isinstance(right, dict) and left.keys() == right.keys():
        return max((max_numeric_difference(left[k], right[k]) for k in left), default=0.)
    if isinstance(left, list) and isinstance(right, list) and len(left) == len(right):
        return max((max_numeric_difference(a, b) for a, b in zip(left, right)), default=0.)
    if type(left) in {int, float} and type(right) in {int, float}:
        return abs(left - right) if math.isfinite(left) and math.isfinite(right) else math.inf
    return 0. if left == right else math.inf


def valid_start(reference, current_private, current_physics):
    private_equal = without_images(reference['private']) == without_images(current_private)
    images_equal = reference['private']['legal_hashes'] == current_private['legal_hashes']
    physics_difference = max_numeric_difference(reference['physics'], current_physics)
    return {'valid': private_equal and images_equal and physics_difference <= 1e-10,
            'nonimage_private_exact': private_equal, 'legal_fields_exact': images_equal,
            'physics_max_abs': physics_difference}


def next_prefix(actions_executed):
    if type(actions_executed) is not int or not 0 <= actions_executed < 500:
        raise ValueError('Episode is outside its declared action budget')
    return min(16, 500 - actions_executed)


def held_out_repeat(rows):
    """Fit the two-candidate diagnostic choice on repeat0; evaluate on repeat1."""
    lookup = {(row['candidate_seed'], row['repeat']): row for row in rows}
    if len(rows) != 4 or len(lookup) != 4 or any((seed, r) not in lookup for seed in (195, 196) for r in (0, 1)):
        return {'resolved': False, 'reason': 'incomplete candidate/repeat panel'}
    if any(not row.get('valid_start') or type(row.get('success')) is not bool for row in rows):
        return {'resolved': False, 'reason': 'invalid setup or unknown outcome'}
    seed = max((195, 196), key=lambda s: lookup[s, 0]['success'])
    return {'resolved': True, 'selected_seed_on_repeat0': seed,
            'success_on_repeat1': lookup[seed, 1]['success'],
            'repeat0_outcomes': [lookup[s, 0]['success'] for s in (195, 196)],
            'repeat1_outcomes': [lookup[s, 1]['success'] for s in (195, 196)],
            'population_opportunity_established': False}
