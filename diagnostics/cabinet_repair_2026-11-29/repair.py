"""Run two development controls on the archived RoboCasa cabinet starts."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

sys.path.insert(0, "/commission")
from branch import array_hash
from worker import CAMS, simulator, snapshot


ARCHIVE = Path("/commission/results/cabinets")
OUT = Path("/outputs")
SLOTS = ((6102, "keep"), (6102, "reseat"), (6101, "keep"), (6101, "reseat"),
         (6101, "fixed_staged"), (6101, "wrist_staged"))


def wrist_target(obs, original_center, normal):
    cam = CAMS[-1]
    rgb = np.asarray(Image.open(obs / (cam + ".png")), dtype=int)
    # This right-hand cabinet has a wood bar on a dark blue panel. Use the
    # visible upper part of the bar, clear of the fingers and lower cabinet knob.
    crop = rgb[90:161, 115:173]
    wood = (crop[:, :, 0] - crop[:, :, 2] > 45) & (crop[:, :, 0] > 90)
    widths = wood.sum(axis=1)
    assert ((widths >= 15) & (widths <= 40)).all(), widths
    mids = np.array([115 + np.flatnonzero(row)[[0, -1]].mean() for row in wood])
    slope, intercept = np.polyfit(np.arange(90, 161), mids, 1)
    assert np.max(np.abs(mids - (slope * np.arange(90, 161) + intercept))) < 2
    with np.load(obs / "observed.npz") as arrays:
        projection = arrays[cam + "_P"][:3]
    # Image line u = slope*v + intercept intersects the previously estimated
    # front of the handle at the intended grip height.
    plane = np.array([1, -slope, -intercept]) @ projection
    matrix = np.stack([plane[:3], normal, [0., 0., 1.]])
    target = np.linalg.solve(matrix, [-plane[3], normal @ original_center, original_center[2]])
    return target, dict(rows=[90, 160], bar_width_range=[int(widths.min()), int(widths.max())],
                        bar_u_at_125=float(slope * 125 + intercept), target=target.tolist())


def extend_arc(original, center, hinge, normal, frame):
    up = np.array([0., 0., 1.])
    sign = np.sign(np.cross(up, center - hinge) @ normal)
    angles = np.deg2rad(99 + np.arange(13) * (77 / 112))
    points = hinge + Rotation.from_rotvec(np.outer(sign * angles, up)).apply(center - hinge)
    motion = np.column_stack([np.diff(points, axis=0) @ frame / .0125,
                              np.outer(sign * np.diff(angles), up @ frame) / .14])
    action = original.copy()
    action[144:156, :6] = np.clip(motion, -.8, .8)
    assert np.array_equal(action[:144], original[:144])
    return action


def staged_commands(original, correction, normal, frame):
    actions = original.copy()
    normal_shift = normal * (normal @ correction)
    sideways = correction - normal_shift
    retreat = .021 * normal
    for first, delta, grip in [(0, retreat, -1), (5, sideways, -1),
                                (10, normal_shift - retreat, -1), (15, np.zeros(3), 1)]:
        actions[first:first + 5] = np.r_[np.clip(delta @ frame / (.0125 * 5), -.8, .8),
                                         np.zeros(3), grip]
    assert np.array_equal(actions[20:], original[20:])
    return actions


def run(seed, route, hold=None):
    suffix = "" if hold is None else "-" + hold
    dest = OUT / f"{seed}-{route}{suffix}"
    if (dest / "result.json").exists():
        return
    dest.mkdir(exist_ok=True)
    source = ARCHIVE / str(seed) / "keep-0"
    before = json.loads((source / "before.json").read_text())
    center, hinge, normal = [np.array(before[k]) for k in ("target_world", "hinge_estimate", "normal")]
    with np.load(source / "plans.npz") as archive:
        common, keep, reseat = [archive[k] for k in ("common", "keep", "reseat")]
    sim = simulator(seed)
    try:
        sim.reset(seed)
        env = sim.env
        model, data = env.sim.model, env.sim.data
        robot = env.robots[0]
        frame = robot.part_controllers["right"].origin_ori.copy()
        names = [model.geom_id2name(j) or "" for j in range(model.ngeom)]
        pads = [j for j, name in enumerate(names) if "finger" in name and "pad_collision" in name]
        handle = {j for j, name in enumerate(names) if env.door_fxtr.name in name and "handle" in name}
        assert len(pads) == 2 and handle
        for command in common:
            sim.step(command)
        views = [np.asarray(Image.open(source / "prefix128" / (cam + ".png")))[::-1] for cam in CAMS]
        digest = array_hash(data.qpos, data.qvel, data.ctrl, *views, common, keep, reseat)
        assert digest == before["prefix_and_plans_sha"], (seed, digest)
        snapshot(sim, dest / "decision")
        original = keep if route == "keep" else reseat
        actions = extend_arc(original, center, hinge, normal, frame)
        info = dict(seed=seed, route=route, original_decision_sha=digest)
        if route.endswith("_staged"):
            if route == "wrist_staged":
                target, reading = wrist_target(dest / "decision", center, normal)
                correction = target - data.geom_xpos[pads].mean(axis=0)
                info["wrist"] = reading
            else:
                # The original 6101 re-seat compensated a -6 mm along-panel bias.
                along = (hinge - center + .045 * normal) / .44
                correction = .006 * along - .001 * normal
            info["correction_world_m"] = correction.tolist()
            actions = staged_commands(actions, correction, normal, frame)
        assert actions.shape == (160, 7) and np.isfinite(actions).all()
        if hold is not None:
            assert seed == 6101 and route.endswith("_staged") and hold in ("before_pull", "after_pull")
            at = 20 if hold == "before_pull" else 160
            close = np.tile(np.r_[np.zeros(6), 1.], (12, 1))
            actions = np.vstack((actions[:at], close, actions[at:]))
            info["hold"] = hold
        np.save(dest / "actions.npy", actions)
        (dest / "before.json").write_text(json.dumps(info, indent=2))
        hinge_name = env.door_fxtr.name + "_doorhinge"
        direction = -1 if env.door_fxtr.orientation == "left" else 1
        trace = []
        def record(step):
            joint = float(data.get_joint_qpos(hinge_name))
            opening = float(next(iter(env.door_fxtr.get_door_state(env=env).values())))
            success = bool(env._check_success())
            assert np.isclose(opening, direction * joint / (np.pi / 2)) and success == (opening >= .9)
            fingers = set()
            collisions = set()
            for contact in data.contact[:data.ncon]:
                a, b = int(contact.geom1), int(contact.geom2)
                other = b if a in handle else a if b in handle else -1
                if other >= 0 and "finger" in names[other]:
                    fingers.add(names[other])
                for hand, obj in ((a, b), (b, a)):
                    if names[hand].startswith(("gripper0", "robot0")) and not names[obj].startswith(("robot0", "gripper0")):
                        collisions.add(names[hand] + "/" + names[obj])
            pad = data.geom_xpos[pads].mean(axis=0)
            return dict(t=step, hinge=joint, opening=opening, success=success, pad=pad.tolist(),
                        contacts=sorted(fingers), robot_environment_contacts=sorted(collisions),
                        arm_qpos=np.asarray(robot._joint_positions).tolist())
        trace.append(record(0))
        for step, command in enumerate(actions, 1):
            sim.step(command)
            trace.append(record(step))
            if step in (15, 20, 32, 144, 156, 160) or (hold is not None and step in (26, 38, 44, 172)):
                snapshot(sim, dest / f"step{step}")
        first = next((r["t"] for r in trace if r["success"]), None)
        result = dict(**info, first_success=first, max_open=max(r["opening"] for r in trace), trace=trace)
        partial = dest / "result.partial"
        partial.write_text(json.dumps(result))
        partial.rename(dest / "result.json")
        print(seed, route, first, result["max_open"], flush=True)
    finally:
        sim.close()


if __name__ == "__main__":
    if sys.argv[1:] == ["repair"]:
        for seed, route in SLOTS:
            subprocess.run([sys.executable, "-Bu", __file__, "slot", str(seed), route], check=True)
    elif sys.argv[1:] == ["repair", "closure"]:
        for route in ("wrist_staged", "fixed_staged"):
            for hold in ("before_pull", "after_pull"):
                subprocess.run([sys.executable, "-Bu", __file__, "closure_slot", "6101", route, hold], check=True)
    else:
        seed, route = int(sys.argv[2]), sys.argv[3]
        assert (seed, route) in SLOTS
        run(seed, route, sys.argv[4] if sys.argv[1] == "closure_slot" else None)
