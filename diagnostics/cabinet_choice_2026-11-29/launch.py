"""Launch a commissioning phase using the project's pinned simulator and GPU lock."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path("/raid/users_data/nsassy/World-Model-Decisions")
BASE = Path(__file__).resolve().parent
GPU = int(os.environ.get("WMD_CABINET_GPU","1"))


def main():
    phase, *args = sys.argv[1:]
    assert phase in ("survey","branch","repair","study","late","latebank")
    assert GPU in (1,2,3) and (GPU == 1 or phase in ("study","late","latebank"))
    output = BASE/"results"
    output.mkdir(exist_ok=True)
    work = BASE/("work" if GPU == 1 else f"work-{GPU}")
    work.mkdir(exist_ok=True)
    image = ROOT/"containers/sif/wmd-sim-f32f0febcb93.sif"
    digest = subprocess.check_output(["sha256sum",str(image)],text=True).split()[0]
    assert digest == json.loads(image.with_suffix(".json").read_text())["sif_sha256"]
    lib = next(Path(s.split("=>")[-1].strip()).resolve() for s in
               subprocess.check_output(["/sbin/ldconfig","-p"],text=True).splitlines() if "libnvidia-gpucomp.so" in s)
    vendor = Path("/usr/share/glvnd/egl_vendor.d/10_nvidia.json")
    binds = [(ROOT/"outputs/future_accuracy_2026-11-22/source01/src","/workspace/src","ro"),
             (BASE,"/code","ro"),(output,"/outputs","rw"),
             (ROOT/"data/robocasa/prepared/assets","/opt/robocasa/robocasa/models/assets","ro"),
             (ROOT/"containers/source/robocasa-readonly/robocasa/models/objects/objects.py","/opt/robocasa/robocasa/models/objects/objects.py","ro"),
             (ROOT/"containers/source/robosuite-lifecycle/robosuite/environments/base.py","/opt/robosuite/robosuite/environments/base.py","ro"),
             (lib,"/opt/wmd-nvidia/"+lib.name,"ro"),(vendor,str(vendor),"ro")]
    entry = "/code/worker.py"
    if phase == "repair":
        binds.append((ROOT/"outputs/cabinet_choice_2026-11-29","/commission","ro"))
        entry = "/code/repair.py"
    if phase == "study":
        binds.extend([(ROOT/"outputs/cabinet_choice_2026-11-29","/commission","ro"),
                      (ROOT/"outputs/cabinet_closure_2026-11-29","/closure","ro")])
        entry = "/code/study.py"
    if phase in ("late","latebank"):
        binds.extend([(ROOT/"outputs/cabinet_choice_2026-11-29","/commission","ro"),
                      (ROOT/"outputs/cabinet_bank_2026-11-29/results","/bank","ro")])
        entry = "/code/late.py" if phase=="late" else "/code/late_bank.py"
        if phase=="latebank" and args and args[0] in ("right-contact-grid","right-contact-crossover"):
            entry = "/code/right_contact_grid.py"
    env = BASE/("sim.env" if GPU == 1 else f"sim-{GPU}.env")
    env.write_text(f"PYTHONPATH=/workspace/src:/opt/robocasa:/opt/robosuite:/code\nPYTHONDONTWRITEBYTECODE=1\nOMP_NUM_THREADS=2\nOPENBLAS_NUM_THREADS=2\nMPLCONFIGDIR=/tmp/mpl\nCUDA_VISIBLE_DEVICES={GPU}\nMUJOCO_EGL_DEVICE_ID={GPU}\nMUJOCO_GL=egl\nPYOPENGL_PLATFORM=egl\nLD_LIBRARY_PATH=/opt/wmd-nvidia:/.singularity.d/libs\n__EGL_VENDOR_LIBRARY_FILENAMES="+str(vendor)+"\n")
    cmd=["singularity","exec","--cleanenv","--containall","--no-home","--no-mount","hostfs,bind-paths,cwd",
         "--net","--network","none","--pwd","/workspace","--workdir",str(work),"--nv"]
    for host,inside,mode in binds:
        assert host.exists(),host
        cmd.extend(["--bind",f"{host}:{inside}:{mode}"])
    cmd.extend(["--env-file",str(env),str(image),"python","-Bu",entry,phase,*args])
    with (ROOT/"tmp"/f"gpu-{GPU}.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        quiet = 0
        until = time.monotonic()+300
        while quiet < 3:
            state=subprocess.check_output(["nvidia-smi","-i",str(GPU),"--query-gpu=uuid,memory.used,utilization.gpu","--format=csv,noheader,nounits"],text=True)
            uuid,mem,util=map(str.strip,state.split(","))
            apps=subprocess.check_output(["nvidia-smi","--query-compute-apps=gpu_uuid","--format=csv,noheader"],text=True)
            assert uuid not in json.loads((ROOT/"configs/dgx-exclusions.json").read_text())["excluded_gpu_uuids"]
            quiet = quiet+1 if uuid not in apps and int(mem)<=512 and int(util)==0 else 0
            if time.monotonic()>until:
                raise TimeoutError(f"Device {GPU} did not become idle: {state}")
            time.sleep(2)
        cpus = sorted(os.sched_getaffinity(0))
        start = min((GPU-1)*2,max(len(cpus)-2,0))
        os.sched_setaffinity(0, cpus[start:start+2])
        subprocess.run(cmd,check=True)


if __name__=="__main__":
    main()
