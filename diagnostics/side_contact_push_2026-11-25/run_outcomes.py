"""Verify the decision seal on the DGX and run the disjoint simulator batches."""
from pathlib import Path
import datetime
import hashlib
import json
import subprocess
import sys

base=Path(__file__).resolve().parents[1]
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main(expected):
    seal=base/"sealed-choices.json"
    assert digest(seal)==expected
    assert json.loads((base/"forecast-status.json").read_text())==[0,0]
    entries=json.loads(seal.read_text())["rows"]
    assert [e["origin"] for e in entries]==list(range(4900,4916))
    for e in entries:
        i=e["origin"]
        assert all(k in e["choices"] for k in ("side","symmetric","side_command","direct_binary","direct_margin"))
        for name,h in e["inputs"].items():
            assert digest(base/"stage/results"/f"{i}-start-0"/name)==h
        for s in e["samples"]:
            for plan,h in zip(("tight","wide"),s["image_hashes"]):
                assert digest(base/f"predict{2+i%2}"/f"{i}-{plan}-{s['seed']}.npz")==h
    assert all(not (base/f"batch{n}/results").exists() for n in (1,2))
    stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (base/"rollout-receipt.json").open("x") as f:
        json.dump(dict(seal_sha256=expected,verified_before_first_trial_utc=stamp),f)
    running=[]
    for n in (1,2):
        with (base/f"batch{n}.log").open("x") as f:
            running.append(subprocess.Popen([sys.executable,"-u",str(base/f"batch{n}/launch.py")],stdout=f,stderr=subprocess.STDOUT))
    status=[p.wait() for p in running]
    (base/"rollout-status.json").write_text(json.dumps(status))
    assert status==[0,0],status

if __name__=="__main__":
    main(sys.argv[1])
