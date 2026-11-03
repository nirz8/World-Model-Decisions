"""Native RoboCasa construction/action boundary. Branch restoration is NOT qualified."""
import math
from numbers import Real
from ..ports import COSMOS_ROBOCASA_V1


ARM_CONFIG = dict(type="OSC_POSE", input_max=1, input_min=-1,
                  output_max=[.05, .05, .05, .5, .5, .5],
                  output_min=[-.05, -.05, -.05, -.5, -.5, -.5],
                  kp=150, damping_ratio=1, impedance_mode="fixed", kp_limits=[0, 300],
                  damping_ratio_limits=[0, 10], position_limits=None, orientation_limits=None,
                  uncouple_pos_ori=True, control_delta=True, interpolation=None, ramp_ratio=.2)


def environment_action(action, dimension):
    a = list(action)
    if len(a) != 7 or any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) for v in a):
        raise ValueError("Expected seven finite denormalized model commands")
    a = [float(v) for v in a]
    if dimension == 7:
        return a
    if dimension == 12:
        return a + [0., 0., 0., 0., -1.]
    raise ValueError(f"Unsupported environment action dimension {dimension}")


class RoboCasaSimulator:
    interface = COSMOS_ROBOCASA_V1
    restoration_qualified = False

    def __init__(self, task="TurnOffMicrowave", layout_and_style_ids=((1, 1),), image_size=224):
        self.task, self.layouts, self.image_size = task, layout_and_style_ids, image_size
        self.env = None
        self._last = None

    def reset(self, seed):
        import copy
        import random
        import numpy as np
        import robocasa
        import robosuite
        self.close()
        random.seed(seed)
        np.random.seed(seed)
        self.env = robosuite.make(
            env_name=self.task, robots="PandaMobile", controller_configs=copy.deepcopy(ARM_CONFIG),
            has_renderer=False, has_offscreen_renderer=True, use_camera_obs=True,
            camera_names=["robot0_agentview_left", "robot0_agentview_right", "robot0_eye_in_hand"],
            camera_heights=self.image_size, camera_widths=self.image_size,
            obj_instance_split="B", layout_and_style_ids=list(self.layouts),
            seed=seed, ignore_done=True, hard_reset=True, control_freq=20, randomize_cameras=False,
            use_object_obs=True, camera_depths=False, generative_textures=None, translucent_robot=False,
        )
        self._last = self.env.reset()
        # Same ten zero-command settling steps as the official evaluator.
        for _ in range(10):
            self._last, _, _, _ = self.env.step(np.zeros(self.env.action_dim))
        return self.observe()

    def observe(self):
        if self.env is None:
            raise RuntimeError("Call reset first")
        # Reading should not update fixture latches, timers or sample observation noise.
        import copy
        return copy.deepcopy(self._last)

    def step(self, action):
        import numpy as np
        actual = environment_action(action, self.env.action_dim)
        self._last, reward, done, info = self.env.step(np.asarray(actual))
        return {"observation": self.observe(), "reward": float(reward), "done": bool(done),
                "success": bool(self.env._check_success()), "actual_action": actual,
                "step": int(self.env.timestep), "sim_time": float(self.env.sim.data.time)}

    def restore(self, _):
        raise NotImplementedError("Arbitrary mid-episode restoration has not been qualified")

    def close(self):
        if self.env is not None:
            self.env.close()
            self.env = None
            self._last = None
