"""Small qualification jobs. Each reports exactly the boundary it exercises."""
import hashlib
import importlib.metadata
import json
import platform
import subprocess
from pathlib import Path


def host_probe():
    result = {"python": platform.python_version(), "platform": platform.platform()}
    commands = {
        "gpu": ["nvidia-smi", "--query-gpu=name,memory.total,memory.free,driver_version,compute_cap", "--format=csv,noheader"],
        "docker": ["docker", "version", "--format", "{{json .}}"],
        "compose": ["docker", "compose", "version"],
    }
    for name, cmd in commands.items():
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
            result[name] = {"returncode": p.returncode, "stdout": p.stdout, "stderr": p.stderr}
        except (OSError, subprocess.TimeoutExpired) as e:
            result[name] = {"error": str(e)}
    return result


def gpu_probe():
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")
    torch.cuda.reset_peak_memory_stats()
    x = torch.ones((256, 256), dtype=torch.bfloat16, device="cuda")
    y = x @ x
    torch.cuda.synchronize()
    if not bool((y == 256).all()):
        raise RuntimeError("Incorrect BF16 CUDA result")
    return {"scope": "small BF16 matmul, not Cosmos", "torch": torch.__version__,
            "cuda": torch.version.cuda, "gpu": torch.cuda.get_device_name(0),
            "capability": list(torch.cuda.get_device_capability(0)),
            "peak_allocated_bytes": torch.cuda.max_memory_allocated(), "passed": True}


def render_probe():
    import numpy as np
    import mujoco
    from OpenGL import GL
    xml = '''<mujoco><visual><global offwidth="128" offheight="128"/></visual>
    <worldbody><light pos="0 0 3"/><camera name="test" pos="0 -2 1" xyaxes="1 0 0 0 .45 .9"/>
    <geom type="plane" size="2 2 .1" rgba=".2 .2 .2 1"/>
    <body pos="0 0 .25"><freejoint/><geom type="sphere" size=".18" rgba="1 0 0 1"/></body>
    </worldbody></mujoco>'''
    hashes = []
    differences = []
    state_errors = []
    # Recreate and destroy context, then test moved geometry and full integration state round-trip.
    for _ in range(3):
        model = mujoco.MjModel.from_xml_string(xml)
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        with mujoco.Renderer(model, 128, 128) as renderer:
            renderer.update_scene(data, camera="test")
            original = renderer.render().copy()
            vendor = GL.glGetString(GL.GL_VENDOR).decode()
            device = GL.glGetString(GL.GL_RENDERER).decode()
            if "NVIDIA" not in vendor:
                raise RuntimeError(f"GPU EGL test silently fell back to {vendor}: {device}")
            if np.ptp(original) < 32 or np.count_nonzero(original[..., 0].astype(int) > original[..., 1].astype(int) + 30) < 30:
                raise RuntimeError("Known-scene color/contrast sentinel failed")
            state_type = mujoco.mjtState.mjSTATE_INTEGRATION
            state = np.empty(mujoco.mj_stateSize(model, state_type))
            mujoco.mj_getState(model, data, state, state_type)
            data.qpos[0] = .45
            mujoco.mj_forward(model, data)
            renderer.update_scene(data, camera="test")
            moved = renderer.render().copy()
            difference = float(np.abs(original.astype(float) - moved).mean())
            if difference <= .1:
                raise RuntimeError("Rendering did not respond to known geometry movement")
            mujoco.mj_setState(model, data, state, state_type)
            mujoco.mj_forward(model, data)
            renderer.update_scene(data, camera="test")
            restored = renderer.render().copy()
            if not np.array_equal(restored, original):
                raise RuntimeError("Known-scene restored image mismatch")
            restored_state = np.empty_like(state)
            mujoco.mj_getState(model, data, restored_state, state_type)
            error = float(np.max(np.abs(state-restored_state)))
            if error > 1e-12:
                raise RuntimeError("Known-scene integration-state round trip failed")
            state_errors.append(error)
            hashes.append(hashlib.sha256(original.tobytes()).hexdigest())
            differences.append(difference)
    if len(set(hashes)) != 1:
        raise RuntimeError("Known scene changed across fresh rendering contexts")
    return {"scope": "MuJoCo known scene only; not RoboCasa/inference coexistence", "passed": True,
            "mujoco": mujoco.__version__, "vendor": vendor, "renderer": device,
            "recreated_contexts": 3, "image_sha256": hashes, "motion_mean_absolute_pixel_change": differences,
            "integration_state_max_abs_error": state_errors}


def sim_import_probe():
    import copy
    import robosuite
    import robocasa
    import numpy as np
    from .adapters.robocasa import ARM_CONFIG, environment_action
    from robocasa.utils.config_utils import refactor_composite_controller_config
    config = refactor_composite_controller_config(copy.deepcopy(ARM_CONFIG), "PandaOmron", ["right"])
    config.setdefault("composite_controller_specific_configs", {})["body_part_ordering"] = ["right", "right_gripper", "base", "torso"]
    if config["type"] != "HYBRID_MOBILE_BASE" or config["body_parts"]["right"]["type"] != "OSC_POSE":
        raise RuntimeError("Unexpected source-composed controller")
    if config["body_parts"]["right"]["gripper"]["type"] != "GRIP":
        raise RuntimeError("Unexpected gripper controller")
    if environment_action(np.zeros(7, dtype=np.float32), 12) != [0.] * 11 + [-1.]:
        raise RuntimeError("NumPy model actions do not map to native simulator commands")
    return {"passed": True, "scope": "package imports and source controller composition, no environment instantiated",
            "robosuite": robosuite.__version__, "robocasa_path": robocasa.__file__,
            "controller": config,
            "runtime": {p: importlib.metadata.version(p) for p in ["mujoco", "numpy", "numba", "scipy"]}}
