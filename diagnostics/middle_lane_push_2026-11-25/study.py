"""Use the earlier frozen predictors and physical audits on the eight middle-lane starts."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = HERE.with_name("paired_push_prediction_2026-11-25")
OUT = ROOT / "outputs" / HERE.name
sys.path.insert(0, str(PREVIOUS))
import forecast
import evaluate
from forecast import PLANS, SEEDS, METHODS, ALL, best, freeze, read, score, sha

STARTS = tuple(range(4700,4708))


def seal():
    # The archived functions use module-level paths. Redirect only the test inputs.
    forecast.OUT = OUT
    source_bank = read(ROOT/"outputs"/PREVIOUS.name/"sealed-choices.json")
    for name,digest in source_bank["frozen"].items():
        assert sha(ROOT/name) == digest, name
    model = read(PREVIOUS/"model.json")
    assert model["development"] == list(range(4500,4508))
    rows = [forecast.predict(i,model) for i in STARTS]
    frozen = dict(source_bank["frozen"])
    sources = [HERE/"protocol.md", HERE/"package.py", HERE/"study.py"]
    for phase in ("stage","rollouts"):
        directory = OUT/phase
        sources.append(directory/"source.json")
        for name,digest in read(directory/"source.json").items():
            assert sha(directory/name) == digest
            sources.append(directory/name)
    sources.extend(sorted((OUT/"code").glob("*.py")))
    assert sha(HERE/"protocol.md")==sha(OUT/"code/protocol.md")
    for f in sources:
        frozen[str(f.relative_to(ROOT))] = sha(f)
    freeze(OUT/"sealed-choices.json",dict(frozen=frozen,rows=rows))
    print("sealed",len(rows),"starts",sha(OUT/"sealed-choices.json"))
    for row in rows:
        print(row["origin"],row["choices"]["command"],row["choices"]["both"],row["choices"]["command_fit"])


def paired(rows, method, baseline):
    choices=[r["choices"] for r in rows]
    delta=[int(r["completed"][method])-int(r["completed"][baseline]) for r in rows]
    cells=[(delta[k],delta[k+4]) for k in range(4)]
    # Enumerate all 4^4, equally probable, paired, within-cell bootstrap resamples.
    by_cell=[[a+b for a,b in product(cell, repeat=2)] for cell in cells]
    draws=np.sort([sum(one)/len(rows) for one in product(*by_cell)])
    limits=[float(draws[int(np.ceil(q*len(draws)))-1]) for q in (.025,.975)]
    return dict(switches=sum(c[method]!=c[baseline] for c in choices),
                fixes=delta.count(1),breaks=delta.count(-1),net=sum(delta),
                gain_fraction=sum(delta)/len(rows),interval_95=limits)


def grade():
    evaluate.OUT = OUT
    bank = read(OUT/"sealed-choices.json")
    receipt = read(OUT/"rollout-receipt.json")
    assert receipt["seal_sha256"]==sha(OUT/"sealed-choices.json")
    for name,digest in bank["frozen"].items():
        assert sha(ROOT/name)==digest,name
    assert read(OUT/"forecast-status.json")==[0,0] and (OUT/"rollout-status.txt").read_text().strip()=="0"
    assert read(OUT/"rollouts/results/finished.json")==[[i,p,0] for i in STARTS for p in PLANS]
    for gpu in (2,3):
        expected=[dict(seed=s,steps=5,frames=(5 if s==195 else 6))
                  for _ in STARTS[gpu-2::2] for s in (195,*SEEDS,*SEEDS)]
        assert read(OUT/f"predict{gpu}/calls.json")==expected
    rows=[]
    for i,entry in zip(STARTS,bank["rows"],strict=True):
        assert i==entry["origin"]
        staged=OUT/"stage/results"/f"{i}-start-0"
        for name,h in entry["inputs"].items():
            assert sha(staged/name)==h
        routes, cmds=zip(*(evaluate.verify_route(i,p,staged,entry) for p in PLANS))
        np.testing.assert_array_equal(cmds[0][32:],cmds[1][32:])
        assert not np.array_equal(cmds[0][:32],cmds[1][:32])
        sign=entry["sign"]
        assert sign==(1 if (i-4700)&1 else -1)
        truth=np.array([r["endpoint"]["truth"] for r in routes])
        init=np.array(routes[0]["initial"]["truth"])
        _,offset,yaw=forecast.block(init,sign)
        assert .0279<=offset<=.0311 and (yaw*sign>0)==bool((i-4700)&2)
        post=entry["initial"][2]
        np.testing.assert_array_equal(routes[0]["post"],routes[1]["post"])
        success={p:r["success"] for p,r in zip(PLANS,routes)}
        choices=dict(entry["choices"])
        true_scores={p:score(m,post) for p,m in zip(PLANS,truth)} if post is not None else {}
        choices["true_pose"]=best(true_scores) if true_scores else "tight"
        choices["true_scene"]=best({p:score(m,routes[0]["post"]) for p,m in zip(PLANS,truth)})
        samples=entry["samples"]
        for s in samples:
            for p,h in zip(PLANS,s["image_hashes"]):
                assert sha(OUT/f"predict{2+i%2}"/f"{i}-{p}-{s['seed']}.npz")==h
        if samples:
            for m in METHODS:
                scores=np.mean([[score(pose,post) for pose in s["poses"][m]] for s in samples],axis=0)
                np.testing.assert_allclose(scores,entry["scores"][m],rtol=0,atol=1e-12)
                assert best(dict(zip(PLANS,scores)))==choices[m]
        physical={}
        for p,r in zip(PLANS,routes):
            t=r["trace"]
            physical[p]=dict(first_hit=r["first_hit"],off_table=any(not step["on"] for step in t),
                             final_lane_margin_mm=1000*(.075-abs(t[-1]["block"][1])),
                             final_line_margin_mm=1000*(t[-1]["min_x"]-.105))
        rows.append(dict(origin=i,offset_mm=offset*1000,success=success,choices=choices,
                         completed={m:success[p] for m,p in choices.items()},scores=entry["scores"],
                         true_scores=true_scores,physical=physical,readable=sum(sum(s["readable"]) for s in samples),
                         errors={m:evaluate.accuracy(samples,truth,m) for m in METHODS} if samples else {}))
    methods=(*ALL,"true_pose","true_scene")
    totals={m:sum(r["completed"][m] for r in rows) for m in methods}
    errors={m:{k:float(np.mean([r["errors"][m][k] for r in rows if r["errors"]]))
               for k in ("absolute_mm","difference_mm","mean_difference_mm")}
            for m in METHODS} if any(r["errors"] for r in rows) else {}
    patterns=Counter("both" if all(r["success"].values()) else next((p for p,v in r["success"].items() if v),"neither") for r in rows)
    comparisons={f"{m}_vs_{b}":paired(rows,m,b) for m,b in
                 [("both","command"),("command_fit","command"),("both","command_fit"),("both","raw"),
                  ("both","direct"),("both","tight"),("both","wide"),("true_pose","command")]}
    summary=dict(starts=len(rows),executions=len(rows)*2,forecasts=48,readable=sum(r["readable"] for r in rows),
                 starts_with_pose_errors=sum(bool(r["errors"]) for r in rows),ceiling=sum(any(r["success"].values()) for r in rows),
                 patterns=dict(patterns),completions=totals,errors=errors,comparisons=comparisons)
    freeze(HERE/"results.json",dict(seal=receipt,summary=summary,rows=rows))
    print(summary)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["seal","grade"])
    stage=parser.parse_args().stage
    (seal if stage=="seal" else grade)()
