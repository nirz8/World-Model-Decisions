"""Contracts and outcome accounting for the frozen48-branch grasp comparison."""
import math
import json

from .core import digest
from .comparison import summarize_origin

ORIGINS = [210, 211, 212, 213]
CANDIDATES = STREAMS = [195, 196, 197]


def slots():
    return [{'origin': o, 'arm': arm, 'candidate_seed': c, 'continuation_seed': s, 'repeat': r,
             'valid_start': False, 'completed': False, 'success': None, 'status': 'not_started'}
            for o in ORIGINS for arm in ['full32', 'feedback16']
            for c in (CANDIDATES if arm == 'full32' else [195]) for r, s in enumerate(STREAMS)]


def require_protocol(p):
    required = {'task': 'CoffeeSetupMug', 'layout': 1, 'style': 1, 'environment_seeds': ORIGINS,
                'decision_action_index': 96, 'candidate_seeds': CANDIDATES, 'continuation_seeds': STREAMS,
                'primary_branches_maximum': 36, 'feedback_controls_maximum': 12, 'feedback_control_candidate': 195,
                'candidate_execution_steps': 32, 'feedback_control_execution_steps': 16,
                'continuation_execution_steps': 16, 'max_episode_actions': 600, 'control_hz': 20,
                'new_candidates_maximum': 8, 'model_queries_total_maximum': 1460,
                'model_queries_per_phase_maximum': 100, 'coordinator_timeout_seconds': 25200,
                'retry_or_replacement_allocated': False, 'extra_sensitivity_proposals': 0,
                'development_start_rgb_max_abs': 1, 'development_start_rgb_max_changed_channels': 300,
                'physics_max_abs_tolerance': 1e-10}
    if any(p.get(k) != v for k, v in required.items()):
        raise ValueError('Frozen grasp comparison changed')


def validate_prefix(p, origin):
    a = p['actions']
    if (origin not in ORIGINS or p['origin'] != origin or p['decision_action_index'] != 96 or len(a) != 96 or
            any(len(row) != 7 or any(type(x) not in (float, int) or not math.isfinite(x) for x in row) for row in a) or
            digest(a) != p['actions_sha256']):
        raise ValueError('Prefix command/origin identity failed')
    return a


def step_contract(cmd, count, first_done, arm, current_digest, anchor_digest):
    expected = {'kind', 'candidate', 'candidate_input_digest', 'current_input_digest', 'steps'}
    if set(cmd) != expected or cmd['kind'] != 'step' or cmd['current_input_digest'] != current_digest:
        raise ValueError('Unexpected or noncurrent grasp request')
    if arm not in {'full32', 'feedback16'} or not 96 <= count < 600:
        raise ValueError('Not a live grasp branch')
    if not first_done:
        n = 32 if arm == 'full32' else 16
        source = anchor_digest
        if count != 96:
            raise ValueError('First candidate must start at96')
    else:
        n, source = min(16, 600-count), current_digest
        if count % 16:
            raise ValueError('Continuation outside a feedback boundary')
    if cmd['steps'] != n or cmd['candidate_input_digest'] != source:
        raise ValueError('Candidate horizon or conditioning mismatch')
    return n, source


def summarize(rows, origins):
    out = {'branches': len(rows), 'successful': sum(r['success'] is True for r in rows),
           'failed': sum(r['success'] is False for r in rows), 'unknown': sum(r['success'] is None for r in rows),
           'origins': {}}
    for o in ORIGINS:
        full = [{**r, 'technical_duplicate': False} for r in rows if r['origin'] == o and r['arm'] == 'full32']
        values = {c: origins[str(o)]['proposals'][str(c)]['manifest']['value'] for c in CANDIDATES}
        summary = summarize_origin(full, CANDIDATES, STREAMS, values)
        controls = [r for r in rows if r['origin'] == o and r['arm'] == 'feedback16']
        summary['feedback_control_outcomes'] = [next((r['success'] for r in controls if r['continuation_seed'] == s), None) for s in STREAMS]
        summary['feedback_control_compares_only_candidate195'] = True
        out['origins'][str(o)] = summary
    return json.loads(json.dumps(out))
