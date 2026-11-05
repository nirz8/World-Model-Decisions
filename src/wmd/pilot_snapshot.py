"""Private source-inventoried state, never included in a model request."""
import hashlib


def pack(x):
    import numpy as np
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, (tuple, list)):
        return [pack(v) for v in x]
    if isinstance(x, dict):
        return {str(k): pack(v) for k, v in x.items()}
    if x is None or isinstance(x, (str, int, float, bool)):
        return x
    raise TypeError(type(x).__name__)


def snapshot(sim, destination):
    import json
    from pathlib import Path
    import random
    import numpy as np
    from .observation_bundle import KEYS
    e = sim.env
    obs = sim.observe()
    state = {name: np.asarray(getattr(e.sim.data, name)).copy() for name in
             ['qpos', 'qvel', 'act', 'ctrl', 'qacc_warmstart', 'qfrc_applied',
              'xfrc_applied', 'mocap_pos', 'mocap_quat', 'userdata']}
    state['time'] = np.asarray(e.sim.data.time)
    destination = Path(destination)
    np.savez_compressed(destination / 'initial-physics.npz', **state)
    (destination / 'initial-physics.json').write_text(json.dumps(pack(state)) + '\n')
    controllers = {}
    for index, robot in enumerate(e.robots):
        for name, c in robot.part_controllers.items():
            row = {'class': type(c).__name__}
            for field in ['goal_pos', 'goal_ori', 'origin_pos', 'origin_ori', 'goal_qpos',
                          'goal_vel', 'kp', 'kd', 'control_dim', 'use_delta', 'input_type',
                          'input_ref_frame', '_goal_update_mode', 'new_update']:
                if hasattr(c, field):
                    try:
                        row[field] = pack(getattr(c, field))
                    except TypeError:
                        row[field] = {'unknown_type': type(getattr(c, field)).__name__}
            controllers[str(index) + ':' + name] = row
    report = {
        'timestep': e.timestep, 'cur_time': e.cur_time, 'done': e.done,
        'controllers': controllers,
        'grippers': {str(i): {k: {'class': type(g).__name__, 'current_action': pack(g.current_action)}
                              for k, g in r.gripper.items()} for i, r in enumerate(e.robots)},
        'fixture_latches': {k: pack(v._turned_on) for k, v in e.fixtures.items() if hasattr(v, '_turned_on')},
        'env_rng': pack(e.rng.bit_generator.state), 'python_rng': pack(random.getstate()),
        'numpy_rng': pack(np.random.get_state()),
        'observables': {k: {f: pack(getattr(v, f)) for f in
                            ['_time_since_last_sample', '_current_delay', '_current_observed_value', '_sampled']
                            if hasattr(v, f)} for k, v in e._observables.items()},
        'obs_cache': pack(e._obs_cache),
        'legal_shapes': {k: list(obs[k].shape) for k in KEYS},
        'legal_hashes': {k: hashlib.sha256(np.ascontiguousarray(obs[k]).tobytes()).hexdigest() for k in KEYS},
    }
    (destination / 'initial-private-state.json').write_text(json.dumps(report, indent=2) + '\n')
    return report
