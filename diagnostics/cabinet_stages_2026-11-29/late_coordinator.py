"""Resume the registered wrist comparison in order across workstation and DGX checkpoints."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUTPUT=ROOT/"outputs"
REMOTE="/raid/users_data/nsassy/World-Model-Decisions/outputs/"
BANK="cabinet_latebank_2026-11-29";VISION="cabinet_vision_2026-11-29"
PHASE="late-qualification"
SSH=["ssh","-o","BatchMode=yes","-o","ConnectTimeout=12","lab-dgx"]
env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")

def invoke(args,capture=False):
    p=subprocess.run(args,cwd=ROOT,env=env,check=True,timeout=360,
                     stdout=subprocess.PIPE if capture else None,text=True)
    return p.stdout.strip() if capture else None

def remote(cmd):
    return invoke(SSH+[cmd],True)

def pull():
    for folder,tail in ((BANK,"/"),(VISION,"/results/")):
        dest=OUTPUT/(folder+tail)
        dest.mkdir(parents=True,exist_ok=True)
        invoke(["rsync","-ar","--timeout=45","--exclude","work*","--exclude","*.partial*","--exclude","__pycache__",
                "lab-dgx:"+REMOTE+folder+tail,str(dest)+"/"])

    invoke(["rsync","-ar","--include","late*.status","--exclude","*",
            "lab-dgx:"+REMOTE+VISION+"/",str(OUTPUT/VISION)+"/"])

def push(files):
    invoke(["rsync","-a","--timeout=45",*[str(HERE/p) for p in files],"lab-dgx:"+REMOTE+BANK+"/"])

def py(script,*args):
    invoke([sys.executable,"-Bu",str(HERE/(script+".py")),*args])

def outputs_ready(phase,kind,n):
    d=OUTPUT/VISION/"results"/(kind+"-"+phase)
    return len(list(d.glob("*.npz")))==n

def once(session,parent,log,command):
    base=REMOTE+parent
    if remote("test -e "+base+"/"+log+".status && cat "+base+"/"+log+".status || true")=="0":
        return
    probe=remote("tmux -L wmd has-session -t "+session+" 2>/dev/null && echo running || true")
    if probe!="running":
        cmd=shlex.join(command)+" > "+log+".log 2>&1; echo $? > "+log+".status"
        remote(shlex.join(["tmux","-L","wmd","new-session","-d","-s",session,"-c",base,cmd]))

def launch_branches():
    files=[PHASE+s for s in ("-choices.json","-forecast-choices.json","-projection-choices.json")]
    receipt=HERE/"late-pre-execution-receipt.json"
    if not receipt.exists():
        # Capture the absence of physical outcomes on the same host that will execute the branches.
        probe=remote("find "+REMOTE+BANK+"/results -path '*/66*/continue/result.json' -o -path '*/66*/steer/result.json'")
        assert not probe,probe
        sources=files+["late-prediction.md","late-bank.md","late-development.json","late-qualification.json","late-fit.npz",
                       "late_forecast_scores.py","late_projection.py","late_progress.py","late_evaluate.py","late_bank.py",
                       "chooser.py","forecast_scores.py","late_predict.py","late_perception.py","model_launch.py"]
        digests={s:hashlib.sha256((HERE/s).read_bytes()).hexdigest() for s in sources}
        receipt.write_text(json.dumps(dict(remote_epoch=int(remote("date +%s")),outcomes_present=0,
                                      files=digests),indent=2)+"\n")
    push(files+[receipt.name])
    for i in (1,2):
        seeds=map(str,range(6600+i-1,6616,2))
        once("wmd-latebank-qual-"+str(i),BANK,"qual"+str(i),
             ["env","WMD_CABINET_GPU="+str(i),"timeout","2200","python3","-Bu","launch.py","latebank",PHASE,"execute",*seeds])
    once("wmd-latebank-realqual",VISION,"late-realqual",["timeout","2700","python3","-Bu","prepare_wave.py",PHASE+"-recorded"])
    print("SEALED AND STARTED",flush=True)

def advance():
    if not (HERE/"late-development-fit.json").exists():
        if not outputs_ready("late-development-recorded","encode",48):
            return "waiting for development images"
        py("late_evaluate","fit")
    if not (HERE/(PHASE+"-choices.json")).exists():
        if not outputs_ready(PHASE+"-current","encode",16):
            return "waiting for independent start images"
        py("late_evaluate","seal",PHASE)
    for phase,n in (("late-development",24),(PHASE,16)):
        if not (HERE/(phase+"-forecast-readout.json")).exists():
            if not outputs_ready(phase+"-current","predict",n*12):
                return "waiting for "+phase+" forecasts"
            py("late_forecast_scores","decode",phase)
    if not (HERE/(PHASE+"-forecast-choices.json")).exists():
        py("late_forecast_scores","seal",PHASE)
    if not (HERE/(PHASE+"-projection-choices.json")).exists():
        py("late_projection","seal",PHASE)
    launch_receipt=OUTPUT/BANK/"qualification-launch.json"
    if not launch_receipt.exists():
        launch_branches()
        launch_receipt.write_text(json.dumps(dict(launched=time.time()))+"\n")
    if not outputs_ready(PHASE+"-recorded","encode",32):
        return "waiting for physical branches and recorded views"
    py("late_audit",PHASE);py("late_evaluate","grade",PHASE)
    py("late_forecast_scores","grade",PHASE);py("late_projection","grade",PHASE)
    py("late_progress",PHASE);py("late_horizon",PHASE)
    return "complete"

def main():
    prev=None;until=time.monotonic()+4*3600
    while time.monotonic()<until:
        try:
            pull()
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:
            print("Transient transfer failure",e,flush=True)
            time.sleep(25);continue
        failures=[]
        for folder,patterns in ((BANK,("wave*.status","qual*.status")),(VISION,("late-forecast*.status","late-bank-vision.status","late-realqual.status"))):
            for pattern in patterns:
                for f in (OUTPUT/folder).glob(pattern):
                    if f.read_text().strip() not in ("","0"):
                        failures.append(str(f))
        if failures:
            raise RuntimeError("Worker error: "+str(failures))
        status=advance()
        if status!=prev:
            print(time.strftime("%Y-%m-%d %H:%M:%S %Z"),status,flush=True);prev=status
        if status=="complete":
            return
        time.sleep(35)
    raise TimeoutError("Coordinator limit")
if __name__=="__main__":
    main()
