"""On the DGX, verify the sealed choices before starting the two pushes per scene."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent.parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(expected):
    seal = base/"sealed-choices.json"
    assert digest(seal) == expected
    assert json.loads((base/"forecast-status.json").read_text()) == [0,0]
    assert not (base/"rollouts/results").exists()
    bank = json.loads(seal.read_text())
    assert [r["origin"] for r in bank["rows"]] == list(range(4600,4616))
    for r in bank["rows"]:
        i = r["origin"]
        assert len(r["choices"])==9
        for name,sha in r["inputs"].items():
            assert digest(base/"stage/results"/f"{i}-start-0"/name) == sha
        for s in r["samples"]:
            for p,h in zip(("tight","wide"),s["image_hashes"]):
                assert digest(base/f"predict{2+i%2}"/f"{i}-{p}-{s['seed']}.npz")==h
    receipt = dict(seal_sha256=expected, verified_before_first_trial_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    with (base/"rollout-receipt.json").open("x") as f:
        json.dump(receipt,f,indent=2)
    run=subprocess.run([sys.executable,"-u",str(base/"rollouts/launch.py")])
    (base/"rollout-status.txt").write_text(str(run.returncode)+"\n")
    return run.returncode

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("seal_sha256")
    sys.exit(main(parser.parse_args().seal_sha256))
