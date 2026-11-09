"""Frozen eight-episode task contract; no simulator/model dependencies."""
import math

CASES = [(s, 1 if s < 214 else 2, 1 if s < 214 else 2) for s in range(210, 218)]
INSTRUCTION = 'pick the mug from the counter and place it under the coffee machine dispenser'


def require_protocol(p):
    if ([(c['environment_seed'], c['layout'], c['style']) for c in p['cases']] != CASES or
            p['task'] != 'CoffeeSetupMug' or p['policy_seed'] != 195 or
            p['model_chunk_size'] != 32 or p['execution_steps'] != 16 or
            p['max_episode_actions'] != 600 or p['episode_slots'] != 8 or
            p['model_queries_total_maximum'] != 304 or p['model_queries_per_episode_maximum'] != 38 or
            p['coordinator_timeout_seconds'] != 7200 or p['canonical_instruction'] != INSTRUCTION or
            p['new_candidate_branches'] != 0 or p['retries_or_replacements'] != 0 or
            p['automatic_fallback_task'] or p['randomize_cameras']):
        raise ValueError('Frozen coffee allocation changed')


def request_steps(count):
    if type(count) is not int or count not in range(0, 600, 16):
        raise ValueError('Not a live policy boundary')
    return min(16, 600 - count)


def require_observation(m, seed, layout, style, count):
    p = m['provenance']
    if (m['instruction'] != INSTRUCTION or p['task'] != 'CoffeeSetupMug' or
            (p['seed'], p['layout'], p['style']) != (seed, layout, style) or
            p['boundary'] != ('initial' if count == 0 else f'after{count}') or p['settling_steps'] != 10):
        raise ValueError('Task/observation boundary mismatch')


def native_predicate(t):
    for key in ['target_xy_distance', 'target_abs_z_distance', 'gripper_object_distance']:
        if not math.isfinite(t[key]) or t[key] < 0:
            raise ValueError('Invalid private task metric')
    return (t['target_xy_distance'] < .04 and t['target_abs_z_distance'] < .10 and
            t['gripper_object_distance'] > .25)


def validate_trace(steps, task, completed, success, initial_time, initial_step):
    if (len(task) != len(steps) + 1 or task[0]['episode_action_index'] != 0 or
            native_predicate(task[0]) or not math.isfinite(initial_time)):
        raise ValueError('Missing or already-successful initial task state')
    for i, (s, t) in enumerate(zip(steps, task[1:]), 1):
        a = s['actual_action']
        if (s['episode_action_index'] != i or t['episode_action_index'] != i or
                s['step'] != initial_step + i or abs(s['sim_time'] - initial_time - i / 20) > 1e-8 or
                len(a) != 12 or any(type(v) not in (int, float) or not math.isfinite(v) for v in a) or
                a[7:] != [0., 0., 0., 0., -1.] or
                type(s['success']) is not bool or s['success'] != native_predicate(t) or
                t['native_success'] != s['success'] or (s['success'] and i != len(steps)) or
                (s['done'] and not s['success'])):
            raise ValueError('Task/action/clock/first-success contract failed')
    if not 0 < len(steps) <= 600:
        raise ValueError('No complete action trace or task horizon exceeded')
    final = steps[-1]['success']
    if not completed or type(success) is not bool or success != final or (not success and len(steps) != 600):
        raise ValueError('Unknown or incomplete task outcome')
    return {'commands_checked': len(steps), 'first_success': len(steps) if success else None}


def summarize(rows):
    return {'episodes': len(rows), 'successful': sum(r.get('success') is True for r in rows),
            'failed': sum(r.get('success') is False for r in rows),
            'unknown': sum(r.get('success') is None for r in rows),
            'independent_origins': len({r['environment_seed'] for r in rows}),
            'same_state_candidate_comparison': False}
