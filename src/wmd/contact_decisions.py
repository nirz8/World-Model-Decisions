"""Frozen later-decision contracts; no model or simulator dependencies."""
import hashlib
import json
import math


def actions_digest(actions):
    return hashlib.sha256(json.dumps(actions, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def validate_prefix(prefix, seed):
    actions = prefix['actions']
    if (prefix['origin'] != seed or prefix['decision_action_index'] != 240 or len(actions) != 240 or
            any(len(a) != 7 or any(type(x) not in (int, float) or not math.isfinite(x) for x in a) for a in actions) or
            prefix['actions_sha256'] != actions_digest(actions)):
        raise ValueError('Frozen prefix identity, length, finite actions or hash mismatch')
    return actions


def require_boundary(manifest, seed, actions):
    expected = {'task': 'TurnOffMicrowave', 'layout': 1, 'style': 1, 'seed': seed,
                'boundary': 'initial' if actions == 0 else f'after{actions}', 'settling_steps': 10}
    if manifest['provenance'] != expected:
        raise ValueError('Observation is not the declared episode/boundary')


def step_contract(mode, total, first_candidate_done, command, current_digest, anchor_digest, success):
    if set(command) != {'kind', 'candidate', 'candidate_input_digest', 'current_input_digest', 'steps'} or command['kind'] != 'step':
        raise ValueError('Unexpected simulator command')
    if command['current_input_digest'] != current_digest or success or total >= 500:
        raise ValueError('Stale observation or terminal episode')
    count = command['steps']
    if type(count) is not int:
        raise ValueError('Action count must be an integer')
    if mode == 'anchor':
        if total >= 240 or count != 16 or command['candidate_input_digest'] != current_digest:
            raise ValueError('Anchor must use current observation and sixteen-step prefix only')
    elif not first_candidate_done:
        if total != 240 or count != 32 or command['candidate_input_digest'] != anchor_digest:
            raise ValueError('First branch plan must be the full frozen32 at action240')
    elif count != min(16, 500 - total) or command['candidate_input_digest'] != current_digest:
        raise ValueError('Continuation must use current observation and remaining episode budget')


def validate_trace(steps, prefix, completed, success, initial_simulator_time=None):
    """Verify actual full-episode timing, frozen prefix and first-success stopping."""
    if len(steps) > 500 or (completed and not (success or len(steps) == 500)):
        raise ValueError('Invalid completion or action budget')
    time_origin = initial_simulator_time if initial_simulator_time is not None else (steps[0]['sim_time'] - .05 if steps else 0.)
    for index, row in enumerate(steps):
        action = row['actual_action']
        if (row['episode_action_index'] != index + 1 or row['step'] != index + 11 or
                len(action) != 12 or action[7:] != [0., 0., 0., 0., -1.] or
                any(type(x) not in (int, float) or not math.isfinite(x) for x in action) or
                abs(row['sim_time'] - time_origin - (index + 1) / 20) > 1e-8 or
                (row['success'] and index != len(steps) - 1) or row['done']):
            raise ValueError('Command, timing, suffix or first-success trace mismatch')
        if index < min(240, len(prefix)) and action[:7] != prefix[index]:
            raise ValueError('Actual reconstruction differs from frozen prefix')
    if success and (not steps or not steps[-1]['success']):
        raise ValueError('Success lacks an observed successful action')
    return {'commands_checked': len(steps), 'prefix_commands_checked': min(240, len(steps)),
            'first_success_stopping_verified': True, 'control_hz': 20,
            'initial_simulator_time': time_origin}
