"""Cabinet clearance commissioning with exact-replay and matched-action controls."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, "/commission")
from branch import array_hash
from worker import CAMS, simulator, snapshot


OUT = Path("/outputs")
HISTORY = Path("/closure/results/6101-wrist_staged-before_pull")
SOURCE = Path("/commission/results/cabinets/6101/keep-0")


def read(path):
    return json.loads(path.read_text())


def clearance(route, factor):
    dest = OUT / f"yaw-{factor:g}-{route}"
    if (dest / "result.json").exists():
        return
    dest.mkdir(parents=True, exist_ok=True)
    actions = np.load(HISTORY / "actions.npy")
    if route == "keep":
        actions[:32] = np.r_[np.zeros(6), 1.]
    actions[44:, 5] *= factor
    assert abs(actions).max() <= 1 and actions.shape == (172,7)
    np.save(dest / "actions.npy", actions)
    sim = simulator(6101)
    try:
        sim.reset(6101)
        env = sim.env
        model, data = env.sim.model, env.sim.data
        with np.load(SOURCE / "plans.npz") as bank:
            for cmd in bank["common"]:
                sim.step(cmd)
            views = [np.asarray(Image.open(SOURCE/"prefix128"/(cam+".png")))[::-1] for cam in CAMS]
            digest = array_hash(data.qpos, data.qvel, data.ctrl, *views, bank["common"],bank["keep"],bank["reseat"])
        assert digest == read(SOURCE / "before.json")["prefix_and_plans_sha"]
        names = [model.geom_id2name(j) or "" for j in range(model.ngeom)]
        pads = [j for j, name in enumerate(names) if "finger" in name and "pad_collision" in name]
        handle = {j for j,name in enumerate(names) if env.door_fxtr.name in name and "handle" in name}
        assert len(pads)==2 and handle
        records = []
        old = read(HISTORY / "result.json")["trace"]
        def record(t):
            opening = float(data.get_joint_qpos(env.door_fxtr.name + "_doorhinge") / (np.pi / 2))
            success = bool(env._check_success())
            assert (opening >= .9) == success
            touches = set()
            fridge = []
            for contact in data.contact[:data.ncon]:
                a, b = int(contact.geom1), int(contact.geom2)
                finger = a if b in handle else b if a in handle else -1
                if finger >= 0 and "finger" in names[finger]:
                    touches.add(names[finger])
                for arm, obstacle, sign in ((a,b,1),(b,a,-1)):
                    if names[arm].startswith(("robot0","gripper0")) and "fridge" in names[obstacle]:
                        fridge.append(dict(arm=names[arm],obstacle=names[obstacle],pos=contact.pos.tolist(),
                                           toward_obstacle=(sign * contact.frame[:3]).tolist()))
            pad = data.geom_xpos[pads].mean(axis=0).tolist()
            if t==0 or (route=="reseat" and (factor==1 or t<=44)):
                assert opening==old[t]["opening"] and pad==old[t]["pad"] and sorted(touches)==old[t]["contacts"], t
            records.append(dict(t=t, opening=opening, success=success, contacts=sorted(touches),
                                fridge=fridge,pad=pad))
        snapshot(sim, dest/"decision")
        record(0)
        for t, cmd in enumerate(actions, 1):
            sim.step(cmd)
            record(t)
            if t in (32, 110, 172):
                snapshot(sim,dest/f"step{t}")
        result=dict(route=route,factor=factor,source_sha=digest, max_open=max(r["opening"] for r in records),
                    first_success=next((r["t"] for r in records if r["success"]),None), trace=records)
        temp=dest/"result.partial"
        temp.write_text(json.dumps(result))
        temp.rename(dest/"result.json")
        print("FINISHED", route, factor, result["max_open"], result["first_success"], flush=True)
    finally:
        sim.close()


def slot(route, factor):
    subprocess.run([sys.executable,"-Bu",__file__,"slot",route,str(factor)],check=True)
    return read(OUT/f"yaw-{factor:g}-{route}"/"result.json")


if __name__ == "__main__":
    if sys.argv[1:3] == ["study","population"]:
        from population import main
        main(sys.argv[3:])
    elif sys.argv[1:] == ["study","clearance"]:
        slot("reseat",1)
        for factor in (.5,0.,1.5):
            result=slot("reseat",factor)
            if result["first_success"] is not None:
                slot("keep",factor)
                break
    else:
        assert sys.argv[1]=="slot"
        clearance(sys.argv[2],float(sys.argv[3]))
