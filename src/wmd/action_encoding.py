"""Command-equivalent interventions and transparent saved-plan measurements."""

ORIGINS = (210, 211, 212, 213)
PLANS = (5, 20)
REPRESENTATIONS = ('raw', 'command_only', 'permuted')


def require_protocol(p):
    expected = {'schema': 'wmd.action-encoding-screen.v1', 'origins': list(ORIGINS),
        'plans': list(PLANS), 'representations': list(REPRESENTATIONS),
        'future_seeds': [305, 306, 307], 'value_seeds': [405, 406, 407],
        'future_steps': 20, 'value_steps': 20, 'maximum_generation_calls': 146,
        'future_calls': 72, 'value_calls': 72, 'duplicate_calls': 2,
        'duplicate_origins': [210, 211], 'preflight_gpu': 2,
        'gpu_by_origin': {'210': 2, '211': 3, '212': 2, '213': 3},
        'preflight_timeout_seconds': 300, 'origin_timeout_seconds': 1200,
        'coordinator_timeout_seconds': 5400, 'maximum_gpu_job_seconds': 5100,
        'maximum_rounding_correction': 0.00002, 'material_improvement_fraction': .20,
        'minimum_origins_improved': 3, 'maximum_absolute_eef_error_increase_fraction': .05,
        'new_simulator_trials': 0, 'new_states': 0, 'new_weights': 0,
        'training': False, 'visual_judge_calls': 0, 'automatic_retries': False}
    if any(p.get(k) != v for k, v in expected.items()):
        raise ValueError('Changed frozen action-encoding allocation')


def make_equivalent_frames(raw, decode, correction_limit=2e-5):
    """Use the actual decoder to correct only floating-point reduction roundoff.

    There are 56 complete 32x7 copies and no padding. Canonicalization removes
    their generated residuals; reversing their order retains residual magnitudes.
    Up to 56 deterministic correction sites are allowed. This search uses only
    decoder output, never predicted/actual futures or success labels.
    """
    import numpy as np
    raw = np.asarray(raw)
    if raw.dtype != np.float32 or raw.shape != (16, 28, 28) or not np.isfinite(raw).all():
        raise ValueError('Unexpected native action frame')
    copies = raw.reshape(56, 32, 7)
    target = np.asarray(decode(raw), dtype=np.float32)
    if target.shape != (32, 7) or not np.isfinite(target).all():
        raise ValueError('Invalid decoder')
    reversed_copies = copies[::-1].copy()
    reversed_decode = np.asarray(decode(reversed_copies.reshape(raw.shape)),dtype=np.float32)
    # Addition order is not a float32 symmetry. Select only coordinate-wise
    # reversals certified by the native decoder; identity is also a permutation.
    # Each coordinate retains its exact multiset of 56 source values. This uses
    # neither model forecasts nor outcomes, and needs no numerical correction.
    stable = reversed_decode == target
    reversed_copies[:, ~stable] = copies[:, ~stable]
    initial = {'raw': raw.copy(),
        'command_only': np.tile(target[None], (56, 1, 1)).reshape(raw.shape),
        'permuted': reversed_copies.reshape(raw.shape)}
    frames, admissions = {}, {}
    for name, candidate in initial.items():
        frame = candidate.copy()
        # Some reductions oscillate when one summand straddles a rounding tie.
        # Move to the next summand instead of changing the equality criterion.
        for site in range(56):
            for _ in range(4):
                current = np.asarray(decode(frame), dtype=np.float32)
                if np.array_equal(current, target):
                    break
                frame.reshape(56, 32, 7)[site] += (target-current)*np.float32(56)
            if np.array_equal(np.asarray(decode(frame), dtype=np.float32), target):
                break
        correction = float(np.max(np.abs(frame.astype(float)-candidate.astype(float))))
        if correction > correction_limit or not np.array_equal(decode(frame), target):
            raise ValueError(f'Cannot preserve exact command decode for {name}: {correction}')
        residual = frame.reshape(56, 32, 7).astype(float)
        residual -= residual.mean(axis=0, keepdims=True)
        frames[name] = frame
        admissions[name] = {'decoded_equal': True, 'rounding_correction_max': correction,
            'residual_rms': float(np.sqrt(np.mean(residual**2)))}
        if name == 'permuted':
            changed=np.any(frame.reshape(56,32,7) != copies,axis=0)
            if not changed.any() or correction != 0:
                raise ValueError('No nontrivial exactly command-preserving permutation')
            admissions[name]['permuted_coordinates']=int(changed.sum())
            admissions[name]['total_coordinates']=224
    return frames, admissions


def action_effect_error(pred5, pred20, true5, true20):
    import numpy as np
    arrays = [np.asarray(x, dtype=float) for x in (pred5, pred20, true5, true20)]
    if any(x.shape != (9,) or not np.isfinite(x).all() for x in arrays):
        raise ValueError('Invalid 9D proprioception')
    p5, p20, t5, t20 = arrays
    predicted = p20[2:5]-p5[2:5]
    actual = t20[2:5]-t5[2:5]
    return {'eef_effect_error_m': float(np.linalg.norm(predicted-actual)),
        'predicted_eef_effect_m': predicted.tolist(), 'actual_eef_effect_m': actual.tolist(),
        'predicted_effect_size_m': float(np.linalg.norm(predicted)),
        'actual_effect_size_m': float(np.linalg.norm(actual))}
