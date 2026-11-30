"""Late cabinet decision, from the same pre-action state with identical follow-up."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0,"/commission")
from branch import array_hash
from worker import CAMS,snapshot
from wmd.adapters.robocasa import RoboCasaSimulator
from population import setup,read,save


OUT=Path("/outputs")
OPTIONS=("continue","steer")


def geometry(env):
    model=env.sim.model
    names=[model.geom_id2name(j) or "" for j in range(model.ngeom)]
    pads=[j for j,n in enumerate(names) if "finger" in n and "pad_collision" in n]
    handle={j for j,n in enumerate(names) if env.door_fxtr.name in n and "handle" in n}
    assert len(pads)==2 and handle
    return names,pads,handle


def record(env,geo,t):
    names,pads,handle=geo
    data=env.sim.data
    body=env.door_fxtr
    sign=1 if body.orientation=="right" else -1
    hinge=float(data.get_joint_qpos(body.name+"_doorhinge"))
    opening=sign*hinge/(np.pi/2)
    assert (opening>=.9)==bool(env._check_success())
    fingers=set();fridge=False
    for c in data.contact[:data.ncon]:
        a,b=int(c.geom1),int(c.geom2)
        finger=a if b in handle else b if a in handle else -1
        if finger>=0 and "finger" in names[finger]:
            fingers.add(names[finger])
        if any("fridge" in names[n] for n in (a,b)) and any(names[n].startswith(("robot0","gripper0")) for n in (a,b)):
            fridge=True
    return dict(t=t,hinge=hinge,opening=opening,success=opening>=.9,contacts=sorted(fingers),
                fridge=fridge,pad=data.geom_xpos[pads].mean(axis=0).tolist())


def run(case,route,phase):
    seed=case["seed"]
    base=OUT/str(seed); dest=base/route
    completed="before.json" if route=="prepare" else "result.json"
    if (dest/completed).is_file():
        return
    dest.mkdir(parents=True,exist_ok=True)
    canonical=base/("prepare" if (base/"prepare/before.json").is_file() else "continue")
    right=case["fixture"]=="right"
    sim=RoboCasaSimulator(task="RightCommissionCabinet" if right else "LeftCommissionCabinet",
                          layout_and_style_ids=((5,2) if right else (2,1),))
    try:
        sim.reset(seed)
        env=sim.env;data=env.sim.data;geo=geometry(env)
        previous=Path("/bank")/str(seed)/"keep"
        initial_saved=False
        if (canonical/"inputs.npz").exists():
            grip_meta=read(canonical/"grip-info.json")
            with np.load(canonical/"inputs.npz") as z:
                prefix=z["pregrip"];full=z["chosen_grip_plan"]
        elif previous.exists() and phase=="late-development":
            grip_meta=read(previous/"before.json")
            chosen="keep" if right and np.linalg.norm(grip_meta["correction_m"][:2])<=.015 else "reseat"
            with np.load(previous/"plans.npz") as z:
                prefix=z["common"];full=z[chosen]
        else:
            gripfolder=dest/"grip";gripfolder.mkdir(exist_ok=True)
            options,grip_meta,_=setup(sim,case,gripfolder)
            chosen="keep" if right and np.linalg.norm(grip_meta["correction_m"][:2])<=.015 else "reseat"
            full=options[chosen]
            with np.load(gripfolder/"plans.npz") as z:
                prefix=z["common"]
            initial_saved=True
        if not initial_saved:
            for a in prefix:
                sim.step(a)
        chosen="keep" if right and np.linalg.norm(grip_meta["correction_m"][:2])<=.015 else "reseat"
        save(dest/"grip-info.json",grip_meta)
        history=[];inherited=False
        for j,a in enumerate(full[:84],1):
            result=sim.step(a)
            inherited |= result["success"]
            history.append(np.r_[sim._last["robot0_eef_pos"],sim._last["robot0_eef_quat"],sim._last["robot0_gripper_qpos"]])
            if j in (68,76,84):
                snapshot(sim,dest/("decision" if j==84 else f"history{j}"))
        baseline=full[84:].copy()
        steer=baseline.copy()
        steer[:32,5]+=(1 if right else -1)*np.deg2rad(-30)/(32*.14)
        assert np.array_equal(baseline[32:],steer[32:]) and np.abs(steer).max()<=1.
        digest=array_hash(data.qpos,data.qvel,data.ctrl,prefix,full[:84],baseline,steer)
        if (canonical/"before.json").exists():
            assert digest==read(canonical/"before.json")["sha"]
            for cam in CAMS:
                old=np.array(Image.open(canonical/"decision"/(cam+".png")),float)
                new=np.array(Image.open(dest/"decision"/(cam+".png")),float)
                assert abs(new-old).mean()<.01
        np.savez_compressed(dest/"inputs.npz",pregrip=prefix,chosen_grip_plan=full,history=np.array(history),
                            **{"continue":baseline,"steer":steer})
        before=dict(seed=seed,fixture=case["fixture"],original_choice=chosen,sha=digest,
                    pad=data.geom_xpos[geo[1]].mean(axis=0).tolist(),instruction=env.get_ep_meta()["lang"])
        assert before["instruction"]=="open the cabinet door"
        save(dest/"before.json",before)
        if route=="prepare":
            return
        ref=None
        if previous.exists() and phase=="late-development":
            ref=read(previous.parent/chosen/"result.json")["trace"]
        trace=[]
        for j in range(83):
            if j:
                sim.step((baseline if route=="continue" else steer)[j-1])
            row=record(env,geo,j)
            if ref is not None and (j==0 or route=="continue"):
                z=ref[j+84]
                assert all(row[k]==z[k] for k in ("hinge","contacts","pad","fridge"))
            trace.append(row)
            if j in (16,32,82):
                snapshot(sim,dest/f"step{j}")
        first=0 if inherited else next((r["t"] for r in trace if r["success"]),None)
        result=dict(seed=seed,sha=digest,route=route,trace=trace,first_success=first,inherited=bool(inherited),
                    peak=max(r["opening"] for r in trace))
        save(dest/"result.json",result)
        print("FINISHED",seed,route,first,result["peak"],flush=True)
    finally:
        sim.close()


def main():
    _,phase,mode,*rest=sys.argv[1:]
    spec=read(Path("/code")/(phase+".json"))
    if mode=="slot":
        run(next(c for c in spec if c["seed"]==int(rest[0])),rest[1],phase)
        return
    assert mode in ("collect","prepare","execute")
    for case in spec:
        s=case["seed"]
        if rest and str(s) not in rest:
            continue
        if mode=="execute":
            choices=read(Path("/code")/(phase+"-choices.json"))
            assert set(choices)=={str(c["seed"]) for c in spec}
            assert choices[str(s)]["sha"]==read(OUT/str(s)/"prepare/before.json")["sha"]
            if phase=="late-confirmation":
                forecasts=read(Path("/code")/(phase+"-forecast-choices.json"))
                assert set(forecasts)==set(choices) and forecasts[str(s)]["sha"]==choices[str(s)]["sha"]
        for route in (("prepare",) if mode=="prepare" else OPTIONS):
            subprocess.run([sys.executable,"-Bu",__file__,"latebank",phase,"slot",str(s),route],check=True)


if __name__=="__main__":
    main()
