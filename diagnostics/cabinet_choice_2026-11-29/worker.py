"""Commission the cabinet choice in the native RoboCasa evaluator."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image
from robosuite.utils.camera_utils import get_camera_transform_matrix
from robocasa.environments.kitchen.single_stage.kitchen_doors import OpenSingleDoor
from wmd.adapters.robocasa import RoboCasaSimulator

OUT = Path("/outputs")
CAMS = ("robot0_agentview_left","robot0_agentview_right","robot0_eye_in_hand")
CASES = (6100,6101,6102,6103)

class LeftCommissionCabinet(OpenSingleDoor):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,door_id="cab_1_right_group",**kwargs)


class RightCommissionCabinet(OpenSingleDoor):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,door_id="cab_2_right_group",**kwargs)


def case(i):
    assert i in CASES
    return ("RightCommissionCabinet",5,2) if i%2 else ("LeftCommissionCabinet",2,1)


def simulator(i):
    task,layout,style=case(i)
    return RoboCasaSimulator(task=task, layout_and_style_ids=((layout,style),))


def directory(i):
    return OUT/"cabinets"/str(i)


def snapshot(sim, directory):
    directory.mkdir(parents=True,exist_ok=True)
    obs = sim._last
    arrays = {k:obs[k] for k in ("robot0_eef_pos","robot0_eef_quat","robot0_gripper_qpos")}
    for cam in CAMS:
        frame = obs[cam+"_image"][::-1].copy()
        Image.fromarray(frame).save(directory/(cam+".png"))
        arrays[cam+"_P"] = get_camera_transform_matrix(sim.env.sim,cam,*frame.shape[:2])
    np.savez(directory/"observed.npz",**arrays)
    return hashlib.sha256(b"".join(np.ascontiguousarray(obs[c+"_image"]).tobytes() for c in CAMS)).hexdigest()


def survey(i):
    sim=simulator(i)
    try:
        sim.reset(i)
        e=sim.env
        d=directory(i)/"reset"
        h=snapshot(sim,d)
        task,layout,style=case(i)
        assert type(e.door_fxtr).__name__=="SingleCabinet"
        meta=dict(seed=i,layout=layout,style=style,images_sha=h,instruction=e.get_ep_meta()["lang"],
                  fixture=e.door_fxtr.name,fixture_type=type(e.door_fxtr).__name__)
        (d/"reset.json").write_text(json.dumps(meta,indent=2))
        print(meta,flush=True)
    finally:
        sim.close()


if __name__=="__main__":
    if sys.argv[1]=="survey":
        for i in CASES:
            if not (directory(i)/"reset/reset.json").exists():
                survey(i)
    elif sys.argv[1]=="branch" and len(sys.argv)==2:
        slots=[(i,p,0) for i in CASES for p in ("keep","reseat")]
        slots.extend((CASES[0],p,1) for p in ("keep","reseat"))
        for i,p,rep in slots:
            if not (directory(i)/f"{p}-{rep}/result.json").exists():
                subprocess.run([sys.executable,"-Bu","/code/worker.py","slot",str(i),p,str(rep)],check=True)
    else:
        from branch import main
        main(sys.argv[2:])
