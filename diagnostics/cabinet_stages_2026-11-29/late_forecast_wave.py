"""Generate only complete, before-action splits, with one resumable worker per GPU."""
from pathlib import Path
import json
import subprocess
import sys
import time

base=Path(__file__).resolve().parent
bank=base.parent/"cabinet_latebank_2026-11-29"
gpu,part=sys.argv[1:]
assert (gpu,part) in (("2","0"),("3","1"))
for phase in ("late-development","late-qualification"):
    ids=[c["seed"] for c in json.loads((bank/(phase+".json")).read_text())]
    folder=base/"inputs"/(phase+"-current")
    deadline=time.monotonic()+3600
    def ready():
        if gpu=="2" and not (bank/"wave2.status").exists():
            return False
        return all((folder/f"{i}.npz").is_file() for i in ids) and (base/"results"/("encode-"+phase+"-current")/"launch-0.json").exists()
    while not ready():
        if time.monotonic()>deadline:
            raise TimeoutError(str(folder))
        time.sleep(8)
    subprocess.run([sys.executable,"-Bu",str(base/"model_launch.py"),"predict",phase+"-current",gpu,part,"2"],check=True)
    print("COMPLETED",phase,"partition",part,flush=True)
