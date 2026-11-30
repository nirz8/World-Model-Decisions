"""Export late decision cameras and the exact continue and steer action chunks."""
import os
import sys
from pathlib import Path

import numpy as np
from vision_inputs import frames


def export(raw,output,phase,mode,seeds):
    folder=output/(phase+"-"+mode)
    folder.mkdir(parents=True,exist_ok=True)
    for s in seeds:
        base=raw/s
        common=base/("prepare" if (base/"prepare/before.json").exists() else "continue")
        current=frames(common/"decision")
        if mode=="current":
            with np.load(common/"decision/observed.npz") as obs,np.load(common/"inputs.npz") as plans:
                values={k:obs[k] for k in ("robot0_eef_pos","robot0_eef_quat","robot0_gripper_qpos")}
                values.update({p:plans[p][:32] for p in ("continue","steer")})
            dest=folder/f"{s}.npz"
            if not dest.exists():
                temp=folder/f"{s}-{os.getpid()}.partial.npz"
                np.savez_compressed(temp,current=current,**values)
                temp.replace(dest)
        elif mode=="recorded":
            for p in ("continue","steer"):
                np.savez_compressed(folder/f"{s}-{p}.npz",current=current,future=frames(base/p/"step32"))
        else:
            raise ValueError(mode)


if __name__=="__main__":
    a=sys.argv[1:]
    export(Path(a[0]),Path(a[1]),a[2],a[3],a[4:])
