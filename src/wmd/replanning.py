"""Explicit cached-fragment contracts, separate from fresh candidate pairing."""
from .core import digest
from .pilot_exchange import label

ARMS = {'old_tail': (224, 16), 'fresh_plan': (240, 0)}


def validate_fragment(fragment, origin, manifest=None):
    keys = {'schema_version', 'origin', 'arm', 'decision_action_index', 'source_action_index',
            'offset', 'steps', 'candidate', 'candidate_digest', 'candidate_input_digest',
            'source_observation', 'source_result_sha256', 'digest'}
    if set(fragment) != keys or digest({k: v for k, v in fragment.items() if k != 'digest'}) != fragment['digest']:
        raise ValueError('Fragment identity mismatch')
    arm = fragment['arm']
    if (fragment['schema_version'] != 'wmd.cached-fragment.v1' or fragment['origin'] != origin or
            arm not in ARMS or fragment['decision_action_index'] != 240 or fragment['steps'] != 16 or
            (fragment['source_action_index'], fragment['offset']) != ARMS[arm]):
        raise ValueError('Undeclared fragment source, offset, boundary or length')
    label(fragment['candidate'])
    label(fragment['source_observation'])
    if manifest is not None and (manifest['digest'] != fragment['candidate_digest'] or
            manifest['input_digest'] != fragment['candidate_input_digest'] or manifest['seed'] != 195):
        raise ValueError('Cached candidate differs from frozen fragment')
    return fragment['offset'], fragment['steps']


def step_contract(total, first_done, command, current_digest, fragment, success):
    if success or total >= 500 or command.get('current_input_digest') != current_digest:
        raise ValueError('Stale observation or terminal episode')
    if not first_done:
        if (set(command) != {'kind', 'current_input_digest', 'fragment_digest'} or
                command['kind'] != 'fragment' or command['fragment_digest'] != fragment['digest'] or total != 240):
            raise ValueError('Only the frozen sixteen-command fragment is allowed at240')
        return fragment['offset'], 16
    if (set(command) != {'kind', 'candidate', 'candidate_input_digest', 'current_input_digest', 'steps'} or
            command['kind'] != 'step' or command['candidate_input_digest'] != current_digest or
            type(command['steps']) is not int or command['steps'] != min(16, 500 - total)):
        raise ValueError('Continuation must use current input and remaining budget')
    return 0, command['steps']


def summarize(rows):
    """Keep missing/invalid slots explicit; aggregate by start, never as24 states."""
    origins = {}
    for origin in [206, 207, 208, 209]:
        arms = {}
        for arm in ARMS:
            group = [r for r in rows if r['origin'] == origin and r['arm'] == arm]
            known = [r for r in group if r['valid_start'] and r['completed'] and type(r['success']) is bool]
            arms[arm] = {'slots': len(group), 'known': len(known),
                         'successes': sum(r['success'] for r in known),
                         'outcomes': {str(r['continuation_seed']): r['success'] for r in known},
                         'mean': sum(r['success'] for r in known) / 3 if len(known) == 3 else None}
        complete = all(a['known'] == 3 for a in arms.values())
        origins[str(origin)] = {'arms': arms, 'complete': complete,
                               'old_minus_fresh': arms['old_tail']['mean'] - arms['fresh_plan']['mean'] if complete else None}
    return {'origins': origins, 'originating_states': 4,
            'known_outcomes': sum(a['known'] for o in origins.values() for a in o['arms'].values()),
            'scope': 'paired descriptive development diagnostic; four independent starting-state clusters'}
