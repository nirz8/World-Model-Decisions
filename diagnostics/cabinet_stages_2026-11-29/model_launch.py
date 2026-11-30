"""Run the project's pinned Cosmos environment on one split of exported legal inputs."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time


ROOT = Path("/raid/users_data/nsassy/World-Model-Decisions")
BASE = Path(__file__).resolve().parent


def main():
    mode, split, gpuid, part, partitions = sys.argv[1:]
    assert mode in ("encode","predict") and (gpuid in ("2","3") or (gpuid=="1" and split.startswith("late-")))
    assert split.replace("-","").isalnum() and 0 <= int(part) < int(partitions)
    if mode=="predict":
        assert split.endswith("-current")
    out=BASE/"results"/(mode+"-"+split)
    out.mkdir(parents=True,exist_ok=True)
    work=BASE/("work-"+gpuid)
    work.mkdir(exist_ok=True)
    source=ROOT/"outputs/future_accuracy_2026-11-22/source01"
    binds={source/"src":"/workspace/src",source/"configs":"/workspace/configs",
           BASE/"code":"/code",BASE/"inputs"/split:"/inputs",
           ROOT/"containers/python/cosmos-torch270-v4":"/opt/wmd-python",
           ROOT/"containers/source/cosmos-policy-reference-v3":"/opt/cosmos-policy",
           ROOT/"external/robocasa-cosmos-policy":"/opt/robocasa",ROOT/"external/robosuite":"/opt/robosuite",
           ROOT/"models":"/models"}
    cmd=["singularity","exec","--cleanenv","--containall","--no-home","--no-mount","hostfs,bind-paths,cwd",
         "--pwd","/workspace","--workdir",str(work),"--net","--network","none","--nv"]
    for host, inside in binds.items():
        assert host.is_dir(), host
        cmd+=["--bind",f"{host}:{inside}:ro"]
    cmd+=["--bind",f"{out}:/out:rw"]
    for k in ["PYTHONPATH=/workspace/src:/opt/cosmos-policy:/opt/robocasa:/opt/robosuite:/code",
              "WMD_REFERENCE_DTYPE=bfloat16","PYTHONDONTWRITEBYTECODE=1","OMP_NUM_THREADS=2",
              "MKL_NUM_THREADS=2","OPENBLAS_NUM_THREADS=2","HF_HUB_OFFLINE=1","TRANSFORMERS_OFFLINE=1",
              "HF_HOME=/tmp/hf","MPLCONFIGDIR=/tmp/mpl","CUDA_VISIBLE_DEVICES="+gpuid]:
        cmd+=["--env",k]
    entry = "late_predict.py" if mode=="predict" and split.startswith("late-") else "vision.py"
    cmd += [str(ROOT/"containers/sif/pytorch-2.7.0-cu126.sif"),"/opt/wmd-python/bin/python","-Bu",
            "/code/"+entry,mode,part,partitions]
    with (ROOT/"tmp"/f"gpu-{gpuid}.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        quiet = 0
        until = time.monotonic()+300
        while quiet < 3:
            row = subprocess.check_output(["nvidia-smi","-i",gpuid,"--query-gpu=uuid,memory.used,utilization.gpu",
                                           "--format=csv,noheader,nounits"],text=True)
            uuid,mem,util=map(str.strip,row.split(","))
            apps=subprocess.check_output(["nvidia-smi","--query-compute-apps=gpu_uuid","--format=csv,noheader"],text=True)
            assert uuid not in json.loads((ROOT/"configs/dgx-exclusions.json").read_text())["excluded_gpu_uuids"]
            quiet = quiet+1 if uuid not in apps and int(mem)<=512 and int(util)==0 else 0
            if time.monotonic()>until:
                raise TimeoutError(f"Device {gpuid} did not become idle: {row}")
            time.sleep(2)
        receipt = out/(f"launch-extra-gpu1-{mode}.json" if gpuid=="1" else f"launch-{part}.json")
        receipt.write_text(json.dumps(dict(mode=mode,split=split,paths={str(k):v for k,v in binds.items()},
                                           gpu=uuid,started=time.time()),indent=2))
        subprocess.run(cmd,check=True)


if __name__=="__main__":
    main()
