"""Finite, privileged carry/place/release diagnostic; no learned policy."""
import math

ORIGINS = (218, 219, 220, 221)
PLANS = ('body_target', 'handle_target')


def require_protocol(p):
    fixed = {'schema': 'wmd.placement-repair.v1', 'origins': list(ORIGINS),
             'plans': list(PLANS), 'repeats': 2, 'prefix_commands': 96,
             'grasp_commands': 96, 'max_episode_actions': 600, 'control_hz': 20,
             'simulator_jobs_maximum': 16, 'per_job_timeout_seconds': 240,
             'coordinator_timeout_seconds': 4500, 'model_calls': 0,
             'translation_command_cap': .3, 'rotation_command_cap': .3,
             'front_offset_m': .015, 'support_clearance_m': .003,
             'carry_clearance_m': .025, 'release_position_tolerance_m': .012,
             'release_stable_commands': 4, 'release_earliest_relative_index': 192,
             'open_commands': 24, 'withdraw_lift_m': .045,
             'withdraw_outward_m': .34, 'geometry_privileged_proposer': True,
             'native_utility_unchanged': True, 'retries_or_replacements': 0}
    if any(p.get(k) != v for k, v in fixed.items()):
        raise ValueError('Placement allocation changed')


def geometry(mug, target, bottom):
    n = math.hypot(mug[0]-target[0], mug[1]-target[1])
    if not .04 < n < .4 or not -.15 < bottom[2] < -.01:
        raise ValueError('Unexpected placement geometry')
    outward = [(mug[i]-target[i])/n for i in (0, 1)] + [0.]
    desired = [target[i]+.015*outward[i] for i in (0, 1)] + [target[2]-bottom[2]+.003]
    return {'outward': outward, 'desired_object_position': desired,
            'initial_object_position': list(mug)}


class Controller:
    def __init__(self, frozen, orientation):
        self.frozen = frozen
        self.orientation = orientation
        self.stable = 0
        self.release_index = None
        self.release_position = None

    def inside_release_gate(self, mug):
        return math.dist(mug, self.frozen['desired_object_position']) <= .012

    def target(self, relative_index, mug, eef):
        desired = list(self.frozen['desired_object_position'])
        if self.release_index is None:
            self.stable = self.stable+1 if self.inside_release_gate(mug) else 0
            if relative_index >= 192 and self.stable >= 4:
                self.release_index = relative_index
                self.release_position = list(eef)
        if self.release_index is None:
            if relative_index < 32:
                desired[:2] = self.frozen['initial_object_position'][:2]
                desired[2] += .025
                phase = 'lift'
            elif relative_index < 112:
                desired[2] += .025
                phase = 'carry'
            else:
                phase = 'lower' if relative_index < 160 else 'settle'
            return [eef[i]+desired[i]-mug[i] for i in range(3)], 1., phase
        elapsed = relative_index-self.release_index
        goal = list(self.release_position)
        if elapsed < 24:
            phase = 'open'
        else:
            goal[2] += .045
            phase = 'lift_open'
            if elapsed >= 56:
                goal = [goal[i]+.34*self.frozen['outward'][i] for i in range(3)]
                phase = 'withdraw' if elapsed < 120 else 'hold'
        return goal, -1., phase
