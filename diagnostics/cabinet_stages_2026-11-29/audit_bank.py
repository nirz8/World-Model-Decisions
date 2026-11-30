"""Check paired starts, declared physical goals, and original numerical continuations."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from chooser import CAMERAS,ROUTES,read
from evaluate import HERE,OUTPUTS,dump


def audit(phase):
    directory="cabinet_population_2026-11-29" if phase=="explore" else "cabinet_bank_2026-11-29"
    base=OUTPUTS/directory/"results"
    rows=[]
    for case in read(HERE/(phase+".json")):
        seed=case["seed"]
        d=base/str(seed)
        prepared=d/("prepare" if (d/"prepare/before.json").is_file() else "keep")
        before=read(prepared/"before.json")
        sign=1 if before["orientation"]=="right" else -1
        report=dict(seed=seed,fixture=before["fixture"],sha=before["state_and_plans_sha"],
                    wrist_readable=before["wrist"]["readable"],reset_patch_errors=before["reset_patch_errors"])
        initial=None;pix=0.
        for route in ROUTES:
            dest=d/route
            result=read(dest/"result.json")
            assert result["sha"]==read(dest/"before.json")["state_and_plans_sha"]==report["sha"]
            with np.load(dest/"plans.npz") as a,np.load(prepared/"plans.npz") as b:
                for k in ("common","history",*ROUTES):
                    np.testing.assert_array_equal(a[k],b[k])
                assert a[route].shape==(166,7)
                np.testing.assert_array_equal(a["keep"][26:],a["reseat"][26:])
                assert not np.array_equal(a["keep"][:26],a["reseat"][:26])
            for cam in CAMERAS:
                ref=np.asarray(Image.open(prepared/"prefix128"/(cam+".png")),float)
                raw=np.asarray(Image.open(dest/"prefix128"/(cam+".png")),float)
                pix=max(pix,float(abs(raw-ref).mean()))
            t=result["trace"];assert [r["t"] for r in t]==list(range(167))
            if initial is None:
                initial=t[0]
            assert t[0]==initial
            q=np.array([r["hinge"] for r in t])*sign/(np.pi/2)
            np.testing.assert_allclose(q,[r["opening"] for r in t],rtol=0,atol=1e-10)
            np.testing.assert_array_equal(q>=.9,[r["success"] for r in t])
            hits=np.flatnonzero(q>=.9)
            first=int(hits[0]) if len(hits) else None
            assert first==result["first_success"] and abs(q.max()-result["max_open"])<1e-10
            x=t[32]
            report[route]=dict(first_hit=first,peak=float(q.max()),opening32=float(q[32]),
                               bilateral32=all(any(f"finger{i}_" in n for n in x["contacts"]) for i in (1,2)),
                               gap32_mm=x.get("handle_axis_gap_mm"),decision_contacts=initial["contacts"])
        report["worst_decision_view_mae"]=pix
        assert pix<.01,(seed,pix)
        rows.append(report)
    y=np.array([[r[p]["first_hit"] is not None for p in ROUTES] for r in rows])
    result=dict(n=len(rows),keep_only=int(np.count_nonzero(y[:,0]&~y[:,1])),reseat_only=int(np.count_nonzero(y[:,1]&~y[:,0])),
                both=int(np.count_nonzero(y.all(1))),neither=int(np.count_nonzero(~y.any(1))),
                readable=sum(r["wrist_readable"] for r in rows),records=rows)
    dump(HERE/(phase+"-audit.json"),result)
    print(json.dumps({k:v for k,v in result.items() if k!="records"}))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase")
    audit(p.parse_args().phase)
