"""Execute declared cabinet cases with a single verified pre-action bundle per start."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

sys.path.insert(0, "/commission")
from branch import array_hash, observed_geometry, plans, unit
from worker import CAMS, snapshot
from wmd.adapters.robocasa import RoboCasaSimulator
from wmd.targeted_grasp import pose_command
from repair import extend_arc, staged_commands
from perception import bar_target


ROOT = Path("/outputs")


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    temp = path.with_suffix(".partial")
    temp.write_text(json.dumps(value))
    temp.replace(path)


def setup(sim, case, dest):
    env = sim.env
    model, data, robot = env.sim.model, env.sim.data, env.robots[0]
    frame = robot.part_controllers["right"].origin_ori.copy()
    site = robot.eef_site_id["right"]
    pads = [j for j in range(model.ngeom) if "finger" in (model.geom_id2name(j) or "") and
            "pad_collision" in model.geom_id2name(j)]
    assert len(pads) == 2
    pad = lambda: data.geom_xpos[pads].mean(axis=0)
    rot = lambda: data.site_xmat[site].reshape(3,3).copy()
    right = case["fixture"] == "right"
    canonical = 6101 if right else 6102
    snapshot(sim,dest/"reset")
    center, hinge, normal, along = observed_geometry(canonical,dest/"reset")
    # Scene-specific registered stereo marks; measure their appearance on each new reset.
    anchors = read(Path("/code/landmarks.json"))[str(canonical)]
    patch_error = []
    for cam, pixel in zip(CAMS[:2],(anchors["left_grip"],np.mean(anchors["right_bar"],axis=0))):
        u,v = np.rint(pixel).astype(int)
        old = np.asarray(Image.open(Path("/commission/results/cabinets")/str(canonical)/"reset"/(cam+".png")),float)
        new = np.asarray(Image.open(dest/"reset"/(cam+".png")),float)
        patch_error.append(float(abs(old-new)[v-4:v+5,u-4:u+5].mean()))
    up = np.array([0.,0.,1.])
    jaw = rot().T @ unit(data.geom_xpos[pads[0]]-data.geom_xpos[pads[1]])
    jaw = unit(np.r_[jaw[:2],0.])
    basis = np.column_stack((jaw,np.cross(up,jaw),up))
    direction = -normal
    options = [np.column_stack((v,np.cross(direction,v),direction))@basis.T for v in (along,-along)]
    desired = min(options,key=lambda mat:Rotation.from_matrix(mat@rot().T).magnitude())
    grip_center = center + .001*case["height_mm"]*up
    initial_offset = .001*(case["side_mm"]*along+case["depth_mm"]*normal)
    common, history = [], []
    for i in range(128):
        approach = .105*(1-np.clip((i-54)/42,0,1))
        goal = grip_center + initial_offset + approach*normal
        a = pose_command(data.site_xpos[site]+goal-pad(), desired, data.site_xpos[site],rot(),frame,-1 if i<105 else 1)
        sim.step(a)
        common.append(a)
        history.append(np.r_[sim._last["robot0_eef_pos"],sim._last["robot0_eef_quat"],
                             sim._last["robot0_gripper_qpos"]])
        if i in (104,119,127):
            snapshot(sim,dest/f"prefix{i+1}")
    obs = dest/"prefix128"
    with np.load(obs/"observed.npz") as z:
        projection = z[CAMS[-1]+"_P"][:3]
    rgb = np.asarray(Image.open(obs/(CAMS[-1]+".png")))
    for ref in ("prepare","keep"):
        canonical = dest.parent/ref/"prefix128"/(CAMS[-1]+".png")
        if canonical.exists():
            shared = np.asarray(Image.open(canonical))
            assert np.abs(shared.astype(float)-rgb).mean()<.01
            rgb = shared
            break
    target, measurement = bar_target(rgb, projection, grip_center, normal, right)
    correction = target-pad()
    bank = plans(grip_center,hinge+.001*case["height_mm"]*up,normal,frame,initial_offset)
    extended = extend_arc(bank["reseat"],grip_center,hinge+.001*case["height_mm"]*up,normal,frame)
    guided = staged_commands(extended,correction,normal,frame)
    tail = extended[20:].copy()
    if right:
        tail[12:,5] = 0.
    keep = bank["keep"][:26].copy()
    keep[:,:6] *= case["lead_scale"]
    close = np.tile(np.r_[np.zeros(6),1.],(6,1))
    actions = dict(keep=np.vstack([keep,tail]),reseat=np.vstack([guided[:20],close,tail]))
    assert np.array_equal(actions["keep"][26:],actions["reseat"][26:])
    assert all(a.shape==(166,7) and np.abs(a).max()<=1. for a in actions.values())
    digest = array_hash(data.qpos,data.qvel,data.ctrl,np.asarray(common),*actions.values())
    np.savez_compressed(dest/"plans.npz",common=np.array(common),history=np.array(history),**actions)
    info = dict(seed=case["seed"],fixture=case["fixture"],state_and_plans_sha=digest,
                instruction=env.get_ep_meta()["lang"],wrist=measurement,correction_m=correction.tolist(),
                reset_patch_errors=patch_error,center=grip_center.tolist(),normal=normal.tolist(),
                along=along.tolist(), pad=pad().tolist(), orientation=env.door_fxtr.orientation)
    assert info["instruction"]=="open the cabinet door"
    save(dest/"before.json",info)
    return actions,info,pads


def run(case, route):
    seed = case["seed"]
    base = ROOT/str(seed)
    dest = base/route
    if (dest/("before.json" if route=="prepare" else "result.json")).exists():
        return
    dest.mkdir(parents=True,exist_ok=True)
    right = case["fixture"]=="right"
    task = "RightCommissionCabinet" if right else "LeftCommissionCabinet"
    sim = RoboCasaSimulator(task=task,layout_and_style_ids=((5,2) if right else (2,1),))
    try:
        sim.reset(seed)
        env = sim.env
        actions,info,pads = setup(sim,case,dest)
        if route=="prepare":
            return
        canonical = base/("prepare" if (base/"prepare/before.json").exists() else "keep")
        assert info["state_and_plans_sha"]==read(canonical/"before.json")["state_and_plans_sha"]
        model, data = env.sim.model, env.sim.data
        names = [model.geom_id2name(j) or "" for j in range(model.ngeom)]
        handle = {j for j,name in enumerate(names) if env.door_fxtr.name in name and "handle" in name}
        assert handle
        bars = [j for j in handle if names[j].endswith("_handle_handle")]
        trace = []
        def record(t):
            hinge = float(data.get_joint_qpos(env.door_fxtr.name+"_doorhinge"))
            opening = (1 if right else -1)*hinge/(np.pi/2)
            native = bool(env._check_success())
            assert native==(opening>=.9)
            fingers = set()
            fridge = False
            for c in data.contact[:data.ncon]:
                a,b = int(c.geom1),int(c.geom2)
                f = a if b in handle else b if a in handle else -1
                if f>=0 and "finger" in names[f]:
                    fingers.add(names[f])
                if any("fridge" in names[j] for j in (a,b)) and any(names[j].startswith(("gripper0","robot0")) for j in (a,b)):
                    fridge = True
            midpoint=data.geom_xpos[pads].mean(axis=0)
            gap_mm = 1000*float(np.linalg.norm(midpoint[:2]-data.geom_xpos[bars[0],:2])) if len(bars)==1 else None
            trace.append(dict(t=t, hinge=hinge, opening=opening, success=native,contacts=sorted(fingers),
                              fridge=fridge,pad=midpoint.tolist(),handle_axis_gap_mm=gap_mm))
        record(0)
        for t,command in enumerate(actions[route],1):
            sim.step(command)
            record(t)
            if t in (16,26,32,166):
                snapshot(sim,dest/f"step{t}")
        result = dict(seed=seed,route=route,sha=info["state_and_plans_sha"],trace=trace,
                      first_success=next((r["t"] for r in trace if r["success"]),None),
                      max_open=max(r["opening"] for r in trace))
        save(dest/"result.json",result)
        print("FINISHED",seed,route,result["first_success"],result["max_open"],flush=True)
    finally:
        sim.close()


def main(args):
    phase,mode,*rest = args
    spec = read(Path("/code")/(phase+".json"))
    if mode=="slot":
        seed,route = rest
        run(next(c for c in spec if c["seed"]==int(seed)),route)
        return
    assert mode in ("collect","prepare","execute")
    eligible = [case for case in spec if not rest or case["seed"] in set(map(int,rest))]
    for case in eligible:
        seed=case["seed"]
        if mode=="execute":
            assert (ROOT/str(seed)/"prepare/before.json").exists()
            receipt=read(Path("/code")/(phase+"-choices.json"))
            assert set(receipt)=={str(c["seed"]) for c in spec}
            assert receipt[str(seed)]["sha"]==read(ROOT/str(seed)/"prepare/before.json")["state_and_plans_sha"]
            if phase=="confirmation":
                futures=read(Path("/code")/(phase+"-forecast-choices.json"))
                assert set(futures)==set(receipt)
                assert futures[str(seed)]["sha"]==receipt[str(seed)]["sha"]
                assert futures[str(seed)]["fit_sha"]==receipt[str(seed)]["fit_sha"]
        for route in (("prepare",) if mode=="prepare" else ("keep","reseat")):
            subprocess.run([sys.executable,"-Bu","/code/study.py","study","population",phase,
                            "slot",str(seed),route],check=True)
