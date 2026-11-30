"""Export pre-decision inputs and recorded step-32 images to disjoint directories."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


CAMS = ("robot0_eye_in_hand","robot0_agentview_left","robot0_agentview_right")


def frames(d):
    return np.stack([np.asarray(Image.open(d/(cam+".png"))) for cam in CAMS])


def export(source, destination, phase, seeds, mode):
    folder = destination / (phase+"-"+mode)
    folder.mkdir(exist_ok=True,parents=True)
    for seed in seeds:
        base = source / str(seed)
        common = base / ("prepare" if (base/"prepare/before.json").exists() else "keep")
        meta=json.loads((common/"before.json").read_text())
        assert meta["instruction"]=="open the cabinet door"
        current = frames(common/"prefix128")
        if mode=="current":
            with np.load(common/"prefix128/observed.npz") as obs, np.load(common/"plans.npz") as plans:
                vals = {k:obs[k] for k in ("robot0_eef_pos","robot0_eef_quat","robot0_gripper_qpos")}
                vals.update({r:plans[r][:32] for r in ("keep","reseat")})
            np.savez_compressed(folder/f"{seed}.npz",current=current,**vals)
        elif mode=="recorded":
            for route in ("keep","reseat"):
                future=frames(base/route/"step32")
                np.savez_compressed(folder/f"{seed}-{route}.npz",current=current,future=future)
        else:
            raise ValueError(mode)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("phase")
    parser.add_argument("mode",choices=("current","recorded"))
    parser.add_argument("seeds",type=int,nargs="+")
    a=parser.parse_args()
    export(a.source,a.destination,a.phase,a.seeds,a.mode)
