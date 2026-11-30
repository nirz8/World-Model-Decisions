"""Saved-input intervention contract. No simulator or model initialization."""
import numpy as np

ORIGINS = (210, 211, 212, 213)
PLANS = (5, 20)
CONDITIONS = ('own', 'swap_all', 'swap_images', 'swap_proprio')
SLOTS = {'own': (), 'swap_all': (6, 7, 8, 9), 'swap_images': (7, 8, 9), 'swap_proprio': (6,)}


def intervene(recipient, donor, condition):
    if condition not in SLOTS:
        raise ValueError('Unknown intervention')
    for x in (recipient, donor):
        if x.shape != (1, 16, 11, 28, 28) or x.dtype != np.float32 or not np.isfinite(x).all():
            raise ValueError('Invalid saved latent')
    if not np.array_equal(recipient[:, :, :5], donor[:, :, :5]):
        raise ValueError('Different current observation conditioning')
    result = recipient.copy()
    for slot in SLOTS[condition]:
        result[:, :, slot] = donor[:, :, slot]
    return result


def summarize(records):
    expected = {(o, a, r, c) for o in ORIGINS for a in PLANS for r in range(3) for c in CONDITIONS}
    lookup = {}
    for row in records:
        if row.get('duplicate', False):
            continue
        key = (row['origin'], row['plan'], row['repeat'], row['condition'])
        if key in lookup or not np.isfinite(row['value']):
            raise ValueError('Duplicate or invalid score')
        lookup[key] = float(row['value'])
    if set(lookup) != expected:
        raise ValueError('Incomplete score panel')
    origins = []
    for o in ORIGINS:
        conditions = {}
        for c in (*CONDITIONS, 'shared_future5', 'shared_future20'):
            def value(a, r):
                original = c
                if c.startswith('shared_future'):
                    donor = int(c.removeprefix('shared_future'))
                    original = 'own' if a == donor else 'swap_all'
                return lookup[o, a, r, original]
            means = {a: float(np.mean([value(a, r) for r in range(3)])) for a in PLANS}
            choices = [max(PLANS, key=lambda a: value(a, r)) for r in range(3)]
            conditions[c] = {'mean_scores': means, 'margin20_minus5': means[20]-means[5],
                'choice': max(PLANS, key=means.__getitem__), 'seedwise_choices': choices}
        effects = []
        for a in PLANS:
            for c in CONDITIONS[1:]:
                deltas = [lookup[o,a,r,c]-lookup[o,a,r,'own'] for r in range(3)]
                effects.append({'plan': a, 'condition': c, 'deltas': deltas,
                    'mean_delta': float(np.mean(deltas)), 'max_abs_delta': max(map(abs,deltas)),
                    'above_1e_6': sum(abs(d)>1e-6 for d in deltas)})
        origins.append({'origin': o, 'conditions': conditions, 'effects': effects})
    return {'origins': origins, 'original_scores': len(lookup), 'numerical_threshold': 1e-6,
        'new_simulator_trials': 0, 'scope': 'fixed-candidate conditional value sensitivity, development data'}
