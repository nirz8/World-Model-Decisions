"""Check source fingerprints and confirm that every execution followed sealed choices."""
import hashlib
from pathlib import Path
import sys
import numpy as np
from evaluate import HERE,read,dump
from late_evaluate import BANK,OPTIONS

def audit(phase):
    receipt=read(HERE/("late-pre-execution-receipt.json" if phase=="late-qualification" else phase+"-pre-execution.json"))
    pre=receipt["remote_epoch"];files=receipt.get("files",receipt.get("sha"))
    for name,value in files.items():
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==value,name
    seals=[read(HERE/k) for k in files if k.endswith("-choices.json")]
    ids=[r["seed"] for r in read(HERE/(phase+".json"))];assert all(set(s)==set(map(str,ids)) for s in seals)
    times=[]
    for i in ids:
        before=read(BANK/str(i)/"prepare/before.json");assert all(s[str(i)]["sha"]==before["sha"] for s in seals)
        for route in OPTIONS:
            p=BANK/str(i)/route
            assert read(p/"before.json")["sha"]==before["sha"]==read(p/"result.json")["sha"]
            times.append((p/"before.json").stat().st_mtime)
    assert receipt["outcomes_present"]==0 and min(times)>=pre
    summary=dict(sealed_origins=len(ids),branches=2*len(ids),hashes_verified=len(files),choice_files=len(seals),
                 earliest_branch_bundle_after_seal_seconds=float(min(times)-pre),
                 all_execution_bundles_match_sealed_start_and_actions=True)
    dump(HERE/(phase+"-seal-audit.json"),summary)
    print(summary)
if __name__=="__main__":audit(sys.argv[1])
