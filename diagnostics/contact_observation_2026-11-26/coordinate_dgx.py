"""Only common-prefix legal observations and proposed commands enter the model mount."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from datetime import datetime,timezone

BASE=Path(__file__).resolve().parents[1]
DEV=tuple(range(4900,4916))
TEST=tuple(range(5000,5032))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def start(script,args,name):
    with (BASE/(name+".log")).open("x") as f:
        return subprocess.Popen([sys.executable,"-u",str(BASE/script),*args],stdout=f,stderr=subprocess.STDOUT)


def finish(children,filename):
    result=[p.wait() for p in children]
    (BASE/filename).write_text(json.dumps(result))
    assert not any(result),result


def prep():
    inp=BASE/"predict-input"
    inp.mkdir()
    (inp/"instruction.txt").write_text("Push the block past the post and over the finish line.")
    sims=[start(f"prepare{gpu}/launch.py",[],f"prepare{gpu}") for gpu in (1,4)]
    models=[]
    for i in DEV+TEST:
        gpu=(1,4)[i%2]
        side="tight" if i in DEV else "probe"
        d=BASE/f"prepare{gpu}/results"/f"{i}-{side}-0"
        while not (d/"ready").exists():
            if sims[i%2].poll() is not None:
                raise RuntimeError(f"Preparation stopped at {i}")
            time.sleep(2)
        for t0,offset in [(0,0),(16,10000)]:
            k=i+offset
            shutil.copyfile(d/f"legal{t0}.npz",inp/f"{k}.npz")
            for p in ("tight","wide"):
                shutil.copyfile(d/f"{p}-{t0}.npy",inp/f"{k}-{p}.npy")
            (inp/f"{k}.ready").write_text("ready")
        if i in (4900,4901):
            g=2+i%2
            models.append(start("code/launch.py",["predict",str(g)],f"predict{g}"))
    finish(sims,"prepare-status.json")
    finish(models,"forecast-status.json")


def trials(expected):
    path=BASE/"sealed.json"
    assert sha(path)==expected
    data=json.loads(path.read_text())
    assert json.loads((BASE/"forecast-status.json").read_text())==[0,0]
    assert list(map(int,data["test"]))==list(TEST)
    assert sha(BASE/"manifest.json")==data["manifest_sha256"]
    for i in TEST:
        row=data["test"][str(i)]
        for g in ("inner","outer"):
            assert all(v in ("tight","wide") for v in row["live"][g]["choices"].values())
        for n,h in row["input_hashes"].items():
            assert sha(BASE/n)==h
    assert not any((BASE/f"trial{g}/results").exists() for g in (1,4))
    with (BASE/"receipt.json").open("x") as f:
        json.dump(dict(seal_sha256=expected,utc=datetime.now(timezone.utc).isoformat()),f)
    finish([start(f"trial{g}/launch.py",[],f"trial{g}") for g in (1,4)],"trial-status.json")


if __name__=="__main__":
    for n,h in json.loads((BASE/"manifest.json").read_text()).items():
        assert sha(BASE/n)==h
    if sys.argv[1]=="prepare":
        prep()
    else:
        trials(sys.argv[2])
