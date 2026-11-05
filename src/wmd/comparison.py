"""Outcome accounting for a fixed exploratory bank; no simulator/model imports."""
import math
import random
from .pilot_rules import max_numeric_difference, without_images


def admit_start(reference_private, reference_physics, current_private, current_physics, images, protocol):
    """A distinct prospective development allowance; never upgrades strict equality."""
    nonimage = without_images(reference_private) == without_images(current_private)
    physics = max_numeric_difference(reference_physics, current_physics)
    rgb_ok = (images['max_abs'] <= protocol['development_start_rgb_max_abs'] and
              images['changed_channels'] <= protocol['development_start_rgb_max_changed_channels'])
    return {'development_admitted': nonimage and physics <= protocol['physics_max_abs_tolerance']
            and images['proprio_exact'] and images['views_distinct'] and rgb_ok,
            'nonimage_private_exact': nonimage, 'physics_max_abs': physics if math.isfinite(physics) else None,
            'strict_legal_equality': images['changed_channels'] == 0 and images['proprio_exact'],
            'image_comparison': images}


def choose(scores, candidates):
    if set(scores) != set(candidates) or any(type(scores[c]) not in (int, float) or
                                            not math.isfinite(scores[c]) for c in candidates):
        raise ValueError('One finite score per candidate required')
    return max(candidates, key=scores.__getitem__)


def summarize_origin(rows, candidates, streams, native_values):
    primary = [r for r in rows if not r['technical_duplicate']]
    lookup = {(r['candidate_seed'], r['continuation_seed']): r for r in primary}
    complete = (len(primary) == len(lookup) == len(candidates) * len(streams) and
                all((c, s) in lookup and lookup[c, s].get('valid_start') and
                    lookup[c, s].get('completed') and type(lookup[c, s].get('success')) is bool
                    for c in candidates for s in streams))
    result = {'complete_primary_panel': complete,
              'known_primary_outcomes': sum(type(r.get('success')) is bool for r in primary),
              'technical_duplicates_not_counted': sum(r['technical_duplicate'] for r in rows)}
    if not complete:
        return result
    outcomes = {c: [int(lookup[c, s]['success']) for s in streams] for c in candidates}
    means = {c: sum(outcomes[c]) / len(streams) for c in candidates}
    selected = choose(native_values, candidates)
    loo = []
    for held in range(len(streams)):
        training = {c: sum(x for i, x in enumerate(outcomes[c]) if i != held) for c in candidates}
        winner = choose(training, candidates)
        loo.append({'held_out_seed': streams[held], 'selected_candidate': winner,
                    'success': bool(outcomes[winner][held])})
    result.update(candidate_outcomes=outcomes, candidate_means=means,
                  mixed_observed_outcomes=len({x for xs in outcomes.values() for x in xs}) > 1,
                  observed_candidate_means_differ=len(set(means.values())) > 1,
                  native_selected=selected, native_mean=means[selected],
                  first_mean=means[candidates[0]], uniform_mean=sum(means.values()) / len(candidates),
                  leave_one_seed_out=loo, leave_one_seed_out_mean=sum(r['success'] for r in loo) / len(loo))
    return result


def paired_interval(differences, seed, samples=2000):
    """Resample whole originating states, not their correlated candidate rows."""
    if not differences:
        return {'states': 0, 'mean_difference': None, 'interval95': None}
    mean = sum(differences) / len(differences)
    if len(differences) < 2:
        return {'states': len(differences), 'mean_difference': mean, 'interval95': None}
    rng = random.Random(seed)
    values = sorted(sum(rng.choice(differences) for _ in differences) / len(differences) for _ in range(samples))
    return {'states': len(differences), 'mean_difference': mean,
            'interval95': [values[int(.025 * samples)], values[int(.975 * samples)]],
            'scope': 'conditional descriptive bootstrap over this small fixed set of origins'}
