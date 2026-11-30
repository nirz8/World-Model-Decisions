"""Compare short wrist corrections from a verified, partially open cabinet state."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0,"/commission")
from branch import array_hash
from worker import CAMS, snapshot
from wmd.adapters.robocasa import RoboCasaSimulator


def read(path):
    return json.loads(path.read_text())


def run(seed,degrees):
    base=Path("/bank")/str(seed)
    meta=read(base/"keep/before.json")
    assert meta["fixture"]=="right"
    route="keep" if np.linalg.norm(np.asarray(meta["correction_m"])[:2])<=.015 else "reseat"
    source=base/route
    ref=read(source/"result.json")["trace"]
    out=Path("/outputs")/f"{seed}-yaw{degrees}"
    if (out/"result.json").exists():
        return
    out.mkdir(parents=True,exist_ok=True)
    with np.load(source/"plans.npz") as old:
        common=old["common"];original=old[route]
    actions=original[84:].copy()
    actions[:32,5]+=np.deg2rad(degrees)/(32*.14)
    np.testing.assert_array_equal(actions[32:],original[116:])
    assert abs(actions).max()<=1.
    sim=RoboCasaSimulator(task="RightCommissionCabinet",layout_and_style_ids=((5,2),))
    try:
        sim.reset(seed)
        env=sim.env;model=env.sim.model;data=env.sim.data
        names=[model.geom_id2name(j) or "" for j in range(model.ngeom)]
        handle={j for j,s in enumerate(names) if env.door_fxtr.name in s and "handle" in s}
        pads=[j for j,s in enumerate(names) if "finger" in s and "pad_collision" in s]
        assert len(pads)==2 and handle
        for cmd in common:
            sim.step(cmd)
        for t,cmd in enumerate(original[:84],1):
            sim.step(cmd)
            assert data.geom_xpos[pads].mean(axis=0).tolist()==ref[t]["pad"]
            assert float(data.get_joint_qpos(env.door_fxtr.name+"_doorhinge"))==ref[t]["hinge"]
        digest=array_hash(data.qpos,data.qvel,data.ctrl,common,original[:84])
        snapshot(sim,out/"decision")
        np.save(out/"actions.npy",actions)
        (out/"before.json").write_text(json.dumps(dict(seed=seed,original_route=route,sha=digest,degrees=degrees)))
        trace=[]
        for j in range(len(actions)+1):
            if j:
                sim.step(actions[j-1])
            hinge=float(data.get_joint_qpos(env.door_fxtr.name+"_doorhinge"));opening=hinge/(np.pi/2)
            assert (opening>=.9)==bool(env._check_success())
            contacts=set();fridge=False
            for c in data.contact[:data.ncon]:
                a,b=int(c.geom1),int(c.geom2)
                f=b if a in handle else a if b in handle else -1
                if f>=0 and "finger" in names[f]:
                    contacts.add(names[f])
                if any("fridge" in names[x] for x in (a,b)) and any(names[x].startswith(("robot0","gripper0")) for x in (a,b)):
                    fridge=True
            pos=data.geom_xpos[pads].mean(axis=0).tolist()
            if degrees==0:
                old=ref[84+j]
                assert old["hinge"]==hinge and old["pad"]==pos and old["contacts"]==sorted(contacts) and old["fridge"]==fridge
            trace.append(dict(t=j,opening=opening,success=opening>=.9,pad=pos,contacts=sorted(contacts),fridge=fridge))
            if j in (16,32,len(actions)):
                snapshot(sim,out/f"step{j}")
        first=next((r["t"] for r in trace if r["success"]),None)
        result=dict(seed=seed,degrees=degrees,route=route,sha=digest,first_success=first,
                    peak=max(r["opening"] for r in trace),trace=trace)
        temp=out/"result.partial"; temp.write_text(json.dumps(result));temp.rename(out/"result.json")
        print("FINISHED",seed,degrees,first,result["peak"],flush=True)
    finally:
        sim.close()


if __name__=="__main__":
    if sys.argv[1]=="late":
        for s in sys.argv[2:]:
            for angle in (0,-30,30):
                subprocess.run([sys.executable,"-Bu",__file__,"slot",s,str(angle)],check=True)
    else:
        run(int(sys.argv[2]),int(sys.argv[3]))
