"""Checkpointed image preparation and encoding for completed, explicitly named split phases."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time


BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
BANK=ROOT/"outputs/cabinet_bank_2026-11-29"


def run(phase,mode):
    late=phase.startswith("late-")
    bare=phase.removeprefix("late-")
    assert bare in ("development","qualification","confirmation","challenge","right-confirmation") and mode in ("current","recorded")
    bank=ROOT/"outputs/cabinet_latebank_2026-11-29" if late else BANK
    seeds=[str(c["seed"]) for c in json.loads((bank/(phase+".json")).read_text())]
    if mode=="recorded":
        routes=("continue","steer") if late else ("keep","reseat")
        needed=[bank/"results"/s/p/"result.json" for s in seeds for p in routes]
    else:
        branch=("continue" if late else "keep") if bare=="development" else "prepare"
        needed=[bank/"results"/s/branch/"before.json" for s in seeds]
    deadline=time.monotonic()+4*3600
    while not all(p.is_file() for p in needed):
        failed=[p for p in bank.glob("wave*.status") if p.read_text().strip() not in ("","0")]
        if failed or time.monotonic()>deadline:
            raise RuntimeError(f"Missing {sum(not p.is_file() for p in needed)} files for {phase}-{mode}: {failed}")
        time.sleep(10)
    export=["singularity","exec","--cleanenv","--containall","--no-home","--no-mount","hostfs,bind-paths,cwd",
            "--pwd","/tmp","--net","--network","none","--bind",f"{BASE/'code'}:/code:ro",
            "--bind",f"{bank/'results'}:/runs:ro","--bind",f"{BASE/'inputs'}:/input-exports:rw",
            str(ROOT/"containers/sif/wmd-sim-f32f0febcb93.sif"),"python","-Bu",
            "/code/late_vision_inputs.py" if late else "/code/vision_inputs.py",
            "/runs","/input-exports",phase,mode,*seeds]
    subprocess.run(export,check=True)
    split=phase+"-"+mode
    subprocess.run([sys.executable,"-Bu",str(BASE/"model_launch.py"),"encode",split,os.environ.get("WMD_VISION_GPU","3"),"0","1"],check=True)
    print("ENCODED",split,len(seeds),flush=True)


if __name__=="__main__":
    for arg in sys.argv[1:]:
        run(*arg.rsplit("-",1))
