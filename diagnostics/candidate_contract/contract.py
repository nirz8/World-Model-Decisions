"""Draft CPU record checks, not a simulator adapter or validated data collector."""
from copy import deepcopy
import hashlib
import json
import math
import re

CAMERAS = ('wrist', 'left', 'right')
HORIZON = 32


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact_keys(record, keys):
    require(isinstance(record, dict) and set(record) == set(keys), 'unexpected or missing fields')


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def sha(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def training_target(start, length):
    """Source-defined offline row target; never use future episode length as a policy input."""
    require(type(start) is int and type(length) is int and 0 <= start < length, 'invalid episode index')
    available = min(HORIZON, length - start)
    return {'observation_index': min(start + HORIZON, length - 1),
            'actions_available': available, 'padding_actions': HORIZON - available}


def validate_frames(frames):
    require(isinstance(frames, list) and len(frames) == 3, 'three camera records required')
    for frame in frames:
        exact_keys(frame, ('camera', 'image_sha256', 'preprocess_id'))
        require(sha(frame['image_sha256']) and isinstance(frame['preprocess_id'], str) and bool(frame['preprocess_id']), 'invalid image reference')
    require(tuple(f['camera'] for f in frames) == CAMERAS, 'camera order mismatch')


def pair_digest(candidate):
    return digest({k: candidate[k] for k in ('id', 'branch_id', 'sampling_seed',
                  'conditioning_sha256', 'actions_sha256', 'future_sha256', 'horizon')})


def validate_candidate(candidate, branch):
    exact_keys(candidate, ('id', 'branch_id', 'sampling_seed', 'conditioning_sha256',
                          'actions', 'actions_sha256', 'future', 'future_sha256',
                          'native_value', 'horizon', 'pair_sha256'))
    require(isinstance(candidate['id'], str) and bool(candidate['id']), 'missing candidate id')
    require(candidate['branch_id'] == branch['id'], 'wrong branch')
    require(type(candidate['sampling_seed']) is int and candidate['sampling_seed'] >= 0, 'invalid seed')
    require(candidate['conditioning_sha256'] == digest(branch['conditioning']), 'conditioning mismatch')
    require(type(candidate['horizon']) is int and candidate['horizon'] == HORIZON, 'wrong nominal horizon')
    actions = candidate['actions']
    require(isinstance(actions, list) and len(actions) == HORIZON, 'full action chunk must be retained')
    require(all(isinstance(row, list) and len(row) == 7 and all(finite(v) for v in row)
                for row in actions), 'invalid action coordinates')
    validate_frames(candidate['future'])
    require(candidate['native_value'] is None or finite(candidate['native_value']), 'invalid native value')
    require(candidate['actions_sha256'] == digest(actions), 'action hash mismatch')
    require(candidate['future_sha256'] == digest(candidate['future']), 'future hash mismatch')
    require(candidate['pair_sha256'] == pair_digest(candidate), 'action/future pairing changed')


def validate_branch(branch):
    exact_keys(branch, ('id', 'origin_episode_id', 'start_step', 'split', 'snapshot_sha256', 'conditioning'))
    require(all(isinstance(branch[k], str) and bool(branch[k]) for k in ('id', 'origin_episode_id')), 'invalid id')
    require(type(branch['start_step']) is int and branch['start_step'] >= 0, 'invalid start step')
    require(branch['split'] in ('development', 'confirmation'), 'invalid split')
    require(sha(branch['snapshot_sha256']), 'missing snapshot digest')
    exact_keys(branch['conditioning'], ('raw_sha256', 'preprocessed_sha256', 'instruction_sha256'))
    require(all(sha(v) for v in branch['conditioning'].values()), 'invalid conditioning digest')


def collect_candidates(branch, seeds, sample, state_digest):
    """Fake-backend boundary: require caller-declared environment/conditioning invariance.

    state_digest must exclude the deliberately advanced sampling stream. This
    verifies only the fields the fake backend declares, not real simulator state.
    """
    validate_branch(branch)
    require(bool(seeds) and all(type(s) is int and s >= 0 for s in seeds) and len(set(seeds)) == len(seeds), 'sampling seeds must be distinct nonnegative integers')
    expected_state = state_digest()
    original_branch = digest(branch)
    result = []
    for i, seed in enumerate(seeds):
        require(state_digest() == expected_state and digest(branch) == original_branch, 'branch changed')
        conditioning = deepcopy(branch['conditioning'])
        original_conditioning = digest(conditioning)
        payload = sample(seed, conditioning)
        require(digest(conditioning) == original_conditioning, 'sampler mutated conditioning')
        require(state_digest() == expected_state and digest(branch) == original_branch, 'sampler advanced branch')
        exact_keys(payload, ('actions', 'future', 'native_value'))
        candidate = dict(deepcopy(payload), id=f"{branch['id']}:{i}", branch_id=branch['id'],
                         sampling_seed=seed, conditioning_sha256=original_conditioning, horizon=HORIZON)
        candidate['actions_sha256'] = digest(candidate['actions'])
        candidate['future_sha256'] = digest(candidate['future'])
        candidate['pair_sha256'] = pair_digest(candidate)
        validate_candidate(candidate, branch)
        result.append(candidate)
    return result


def scorer_view(candidate, branch):
    """Declared image-evidence arm: identifiers, actions, native value and outcome labels excluded."""
    validate_branch(branch)
    validate_candidate(candidate, branch)
    return {'current_image_sha256': branch['conditioning']['preprocessed_sha256'],
            'instruction_sha256': branch['conditioning']['instruction_sha256'],
            'future': deepcopy(candidate['future'])}


def select(candidate_ids, scores):
    require(bool(candidate_ids) and len(set(candidate_ids)) == len(candidate_ids), 'invalid candidate ids')
    require(set(scores) == set(candidate_ids), 'score set mismatch')
    require(all(finite(v) for v in scores.values()), 'nonfinite score')
    # Explicit first-in-bank tie policy; no oracle/outcome argument.
    return max(candidate_ids, key=lambda cid: scores[cid])


def validate_splits(branches):
    seen = {}
    for branch in branches:
        validate_branch(branch)
        origin = branch['origin_episode_id']
        require(origin not in seen or seen[origin] == branch['split'], 'origin episode crosses split')
        seen[origin] = branch['split']


def forecast_comparison_status(candidate, branch, execution):
    """Keep outcome-valid but unmatched/early-ended rows; never impute their future image."""
    validate_branch(branch)
    validate_candidate(candidate, branch)
    exact_keys(execution, ('candidate_id', 'branch_id', 'pair_sha256', 'executed_steps',
                          'executed_proposal_sha256', 'observed_step', 'continuation_id',
                          'termination', 'validity', 'utility', 'realized_future'))
    require(execution['candidate_id'] == candidate['id'] and execution['branch_id'] == branch['id'], 'wrong outcome join')
    require(execution['pair_sha256'] == candidate['pair_sha256'], 'outcome paired to another sample')
    n = execution['executed_steps']
    require(type(n) is int and 0 <= n <= HORIZON, 'invalid execution count')
    require(execution['executed_proposal_sha256'] == digest(candidate['actions'][:n]), 'wrong executed prefix')
    require(execution['termination'] in ('none', 'success', 'failure', 'time_limit'), 'invalid termination')
    require(execution['validity'] in ('valid', 'setup_invalid'), 'invalid validity')
    require(isinstance(execution['continuation_id'], str), 'missing continuation id')
    require(execution['observed_step'] is None or (type(execution['observed_step']) is int and execution['observed_step'] >= branch['start_step']), 'invalid observation step')
    if execution['validity'] == 'setup_invalid':
        require(execution['utility'] is None, 'invalid setup cannot imply failure')
        return 'setup_invalid'
    require(type(execution['utility']) is int and execution['utility'] in (0, 1), 'invalid binary outcome')
    if execution['realized_future'] is not None:
        validate_frames(execution['realized_future'])
    if execution['termination'] != 'none' and n < HORIZON:
        return 'early_termination'
    if n != HORIZON or execution['continuation_id'] != 'none_before_forecast':
        return 'different_execution_contract'
    if execution['observed_step'] != branch['start_step'] + HORIZON:
        return 'wrong_observation_time'
    if execution['realized_future'] is None:
        return 'missing_observation'
    if [f['preprocess_id'] for f in execution['realized_future']] != [f['preprocess_id'] for f in candidate['future']]:
        return 'different_image_contract'
    return 'matched_nominal_horizon'
