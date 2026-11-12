"""Robot-only recovery calibration; no world-model or full-task utility claim."""
import ast
import math
import struct
import zipfile

ORIGINS = (218, 219, 220, 221)
PLANS = ('base_hold', 'recover_minus', 'recover_plus')
PHASES = ((4, 'open'), (16, 'retreat'), (28, 'realign'),
          (44, 'reapproach'), (52, 'close'), (64, 'lift'))


def require_protocol(p):
    expected = dict(schema='wmd.recovery-calibration.v1', origins=list(ORIGINS),
                    plans=list(PLANS), repeats=2, prefix_commands=96,
                    calibration_commands=64, retreat_m=.04, lateral_m=.04,
                    translation_scale_m=.05, maximum_arm_command=.8,
                    simulator_jobs_maximum=24, per_job_timeout_seconds=180,
                    coordinator_timeout_seconds=4500, model_calls=0,
                    full_task_trials=0, retry_or_replacement_allocated=False)
    if any(p.get(k) != v for k, v in expected.items()):
        raise ValueError('Changed recovery calibration contract')


def phase_target(index, plan):
    """Fixed base-frame displacement from legal decision EEF position."""
    if plan not in PLANS[1:] or not 0 <= index < 64:
        raise ValueError('Expected a recovery command index')
    sign = -1 if plan == 'recover_minus' else 1
    end, phase = next((end, phase) for end, phase in PHASES if index < end)
    target = [0., 0., 0.]
    if phase in ('retreat', 'realign', 'lift'):
        target[2] = .04
    if phase == 'realign':
        target[1] = sign * .04
    return phase, target, (-1. if phase in ('open', 'retreat', 'realign', 'reapproach') else 1.)


def recovery_command(index, plan, anchor_world, current_world, origin_rotation, current_origin_rotation=None):
    """Fixed world targets, converted with the current robot-controller frame."""
    import numpy as np
    anchor, current, rotation = map(np.asarray, (anchor_world, current_world, origin_rotation))
    if anchor.shape != (3,) or current.shape != (3,) or rotation.shape != (3, 3):
        raise ValueError('Malformed robot inputs')
    if not all(np.isfinite(x).all() for x in (anchor, current, rotation)):
        raise ValueError('Nonfinite robot inputs')
    current_rotation=rotation if current_origin_rotation is None else np.asarray(current_origin_rotation)
    if current_rotation.shape!=(3,3) or not np.isfinite(current_rotation).all():
        raise ValueError('Malformed current robot frame')
    phase, offset, grip = phase_target(index, plan)
    target_world = anchor + rotation @ np.asarray(offset)
    command = np.r_[np.clip(current_rotation.T @ (target_world-current) / .05, -.8, .8), [0., 0., 0., grip]]
    return command, phase, target_world


def read_commands(path, rows):
    """Small independent stdlib NPZ parser for the coordinator/auditor host."""
    with zipfile.ZipFile(path) as z:
        raw = z.read('actions.npy')
    assert raw[:6] == b'\x93NUMPY' and raw[6:8] in (b'\x01\x00', b'\x02\x00')
    width = 2 if raw[6] == 1 else 4
    size = struct.unpack('<H' if width == 2 else '<I', raw[8:8+width])[0]
    header = ast.literal_eval(raw[8+width:8+width+size].decode('latin1'))
    assert header['shape'] == (rows, 7) and not header['fortran_order']
    assert header['descr'] in ('<f8', '<f4')
    flat = struct.unpack('<'+str(rows*7)+('d' if header['descr']=='<f8' else 'f'), raw[8+width+size:])
    assert all(math.isfinite(x) for x in flat)
    return [list(flat[i:i+7]) for i in range(0, len(flat), 7)]
