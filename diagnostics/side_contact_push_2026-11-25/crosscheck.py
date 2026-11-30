"""Check for device effects by replaying a preselected angle of each sign on the other GPU."""
import json
import sys
import numpy as np
from package import OUT,sha,write


def package():
    for gpu,origin in [(1,4906),(2,4904)]:
        src=OUT/f"batch{gpu}";dst=OUT/f"control{gpu}"
        dst.mkdir(exist_ok=True)
        manifest=json.loads((src/"source.json").read_text())
        for name,h in manifest.items():
            assert sha(src/name)==h
            s=(src/name).read_text()
            if name=="slots.json":
                s=json.dumps([[origin,p,0] for p in ("tight","wide")])
            write(dst/name,s)
        write(dst/"source.json",json.dumps({n:sha(dst/n) for n in manifest},sort_keys=True))


def verify():
    for gpu,origin in [(1,4906),(2,4904)]:
        dst=OUT/f"control{gpu}"
        assert json.loads((dst/"results/finished.json").read_text())==json.loads((dst/"slots.json").read_text())
        for p in ("tight","wide"):
            name=f"{origin}-{p}-0"
            original=OUT/f"batch{3-gpu}/results"/name
            replay=dst/"results"/name
            assert sha(original/"result.json")==sha(replay/"result.json")
            assert sha(original/"commands.npy")==sha(replay/"commands.npy")
            with np.load(original/"clearance.npz") as a,np.load(replay/"clearance.npz") as b:
                for field in a.files:
                    np.testing.assert_array_equal(a[field],b[field])
    print("Four cross-device physical replays matched the original commands, traces and clearance samples.")


if __name__=="__main__":
    (package if sys.argv[1]=="package" else verify)()
