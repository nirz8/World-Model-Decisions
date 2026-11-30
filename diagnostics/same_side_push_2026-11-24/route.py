"""Create balanced starts and dispatch the archived tight and wide action generators."""
from dataclasses import dataclass

import numpy as np
import tight_route
import wide_route
from wide_route import (ALIGN_Y, FORWARD, FRONT_OFFSET, HALF_SPAN, REAR_MARK, STEER, TAIL,
                        as_pose, read_front, virtual_marks)

PLANS = ('tight', 'wide')
MODULES = {'tight': tight_route, 'wide': wide_route}
STARTS = tuple(range(4500, 4508))


@dataclass(frozen=True)
class Scene:
    bypass: str
    edge: bool
    yaw: float
    block_y: float
    post_y: float


def scene(seed):
    if seed not in STARTS:
        raise ValueError(f'Unallocated start {seed}')
    stratum = seed - STARTS[0]
    sign = 1 if stratum & 1 else -1
    yaw_sign = 1 if stratum & 2 else -1
    edge = bool(stratum & 4)
    rng = np.random.default_rng(seed)
    lateral = sign * (rng.uniform(.038, .052) if edge else rng.uniform(0, .004))
    separation = rng.uniform(.012, .028)
    yaw = yaw_sign * np.deg2rad(rng.uniform(5, 20))
    return Scene('left' if sign == 1 else 'right', edge, yaw, lateral, lateral-sign*separation)


def setup(seed):
    s = scene(seed)
    return s.post_y, s.yaw, s.block_y


def commands(plan, direction, center, pad, basis):
    return MODULES[plan].commands(direction, center, pad, basis)


def best(scores):
    return max(PLANS, key=scores.__getitem__)


def before_action(initial, direction):
    from choice import pose_after, score
    choices = {'always_tight':'tight', 'always_wide':'wide', 'command':'tight'}
    if any(mark is None for mark in initial):
        return dict(direction=direction, readable=False, choices=choices)
    points, post = np.array(initial[:2]), initial[2]
    sign = 1 if direction == 'left' else -1
    forecasts = {}
    for name, module in MODULES.items():
        travel = sign * (module.STEER-module.ALIGN_Y)
        forecasts[name] = pose_after(points, [module.FORWARD, travel, 0])
    scores = {name:score(pose, post) for name,pose in forecasts.items()}
    choices['command'] = best(scores)
    return dict(direction=direction, readable=True, choices=choices, scores=scores,
                forecasts={k:v.tolist() for k,v in forecasts.items()},
                fallback=pose_after(points,[FORWARD,0,0]).tolist())
