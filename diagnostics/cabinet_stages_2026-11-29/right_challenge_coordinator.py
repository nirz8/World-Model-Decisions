"""Run the prospectively selected right-cabinet challenge through final paired grading."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import late_coordinator as c
from evaluate import HERE,read
from late_forecast_scores import decode,seal,grade
CONFIRM=sys.argv[1:]==["confirm"]
PHASE="late-right-confirmation" if CONFIRM else "late-challenge"
TAG="right-confirm" if CONFIRM else "challenge"

B= c.OUTPUT/c.BANK
V= c.OUTPUT/c.VISION
LOCK=HERE/(PHASE+"-pre-execution.json")

def jobs(phase,action):
    spec=read(HERE/(PHASE+".json"))
    for device in (1,2,3):
        seeds=[str(s["seed"]) for j,s in enumerate(spec) if j%3==device-1]
        log=f"late-{TAG}-{action}-{device}"
        args=["env",f"WMD_CABINET_GPU={device}","timeout","2200","python3","-Bu","launch.py","latebank",phase,action,*seeds]
        c.once("wmd-"+log,c.BANK,log,args)

def once_local(name,fn):
    receipt=B/(name+".receipt")
    if not receipt.exists():
        fn()
        receipt.write_text(str(time.time())+"\n")

def progress():
    ids=read(HERE/(PHASE+".json"));n=len(ids);assert n==(64 if CONFIRM else 24)
    def prep():
        c.push([PHASE+".json"])
        jobs(PHASE,"prepare")
    once_local(TAG+"-prepare",prep)
    if sum((B/"results"/str(r["seed"])/"prepare/before.json").exists() for r in ids)<n:
        return "preparing independent initial states"
    def encode(kind):
        log="late-"+TAG+"-encode-"+kind
        c.once("wmd-"+log,c.VISION,log,["timeout","2500","python3","-Bu","prepare_wave.py",PHASE+"-"+kind])
    once_local(TAG+"-encode-current",lambda:encode("current"))
    if not c.outputs_ready(PHASE+"-current","encode",n):
        return "encoding current images"
    if not (HERE/(PHASE+"-choices.json")).exists():
        c.py("late_evaluate","seal",PHASE)
    if not (HERE/(PHASE+"-grid-choices.json")).exists():
        c.py("right_confirm","grid") if CONFIRM else c.py("right_challenge","seal")
    def generate():
        for dev in (1,2,3):
            log=f"late-{TAG}-future-{dev}"
            c.once("wmd-"+log,c.VISION,log,["timeout","2500","python3","-Bu","model_launch.py","predict",PHASE+"-current",str(dev),str(dev-1),"3"])
    once_local(TAG+"-generate",generate)
    if not c.outputs_ready(PHASE+"-current","predict",n*12):
        return "generating action-conditioned forecasts"
    if not (HERE/(PHASE+"-forecast-readout.json")).exists(): decode(PHASE)
    if not (HERE/(PHASE+"-forecast-choices.json")).exists(): seal(PHASE)
    if not (HERE/(PHASE+"-projection-choices.json")).exists(): c.py("late_projection","seal",PHASE)
    if not (HERE/(PHASE+"-augmented-grid-choices.json")).exists(): c.py("right_confirm","augment") if CONFIRM else c.py("right_grid_augment","seal")
    def execute():
        files=[PHASE+s for s in ("-choices.json","-grid-choices.json","-forecast-choices.json","-projection-choices.json","-augmented-grid-choices.json")]
        if not LOCK.exists():
            series="70" if CONFIRM else "69"
            existing=c.remote("find "+c.REMOTE+c.BANK+f"/results -path '*/{series}*/continue/result.json' -o -path '*/{series}*/steer/result.json'")
            assert not existing,existing
            src=files+[PHASE+".json","right-challenge.md","right-contact-results.json","right_challenge.py","right_grid_augment.py","late-fit.npz",
                       "late_forecast_scores.py","late_projection.py","late_evaluate.py","late_bank.py","late_predict.py","model_launch.py"]
            if CONFIRM:
                src.extend(["right-confirmation.md","right_confirm.py"])
            LOCK.write_text(json.dumps(dict(remote_epoch=int(c.remote("date +%s")),outcomes_present=0,
                              sha={k:hashlib.sha256((HERE/k).read_bytes()).hexdigest() for k in src}),indent=2)+"\n")
        c.push(files+[LOCK.name]);jobs(PHASE,"execute")
        encode("recorded")
    once_local(TAG+"-execute",execute)
    if not c.outputs_ready(PHASE+"-recorded","encode",n*2):
        return "executing both wrists and encoding recorded views"
    c.py("late_audit",PHASE);c.py("late_evaluate","grade",PHASE)
    grade(PHASE);c.py("late_projection","grade",PHASE);c.py("late_progress",PHASE);c.py("late_horizon",PHASE)
    if CONFIRM:
        c.py("right_confirm","grade")
    else:
        c.py("right_challenge","grade");c.py("right_grid_augment","grade")
    return "complete"

def main():
    previous=None;deadline=time.monotonic()+3*3600
    while time.monotonic()<deadline:
        try:
            c.pull()
            for folder in (B,V):
                bad=[f.name for f in folder.glob("late-"+TAG+"-*.status") if f.read_text().strip() not in ("","0")]
                if bad:raise RuntimeError(str(bad))
            state=progress()
        except (subprocess.TimeoutExpired,subprocess.CalledProcessError) as err:
            if isinstance(err,subprocess.CalledProcessError) and err.cmd[0] not in ("ssh","rsync"):
                raise
            print("Connection interrupted",err,flush=True);time.sleep(25);continue
        if state!=previous:
            print(time.strftime("%Y-%m-%d %H:%M:%S %Z"),state,flush=True);previous=state
        if state=="complete": return
        time.sleep(32)
    raise TimeoutError("Challenge coordinator reached its time bound")
if __name__=="__main__":main()
