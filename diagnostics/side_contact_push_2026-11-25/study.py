"""Seal all pre-action choices and grade their physical and forecasting comparisons."""
import argparse
from collections import Counter
import sys

import numpy as np
from model import (HERE,ROOT,OLD,OUT,STARTS,LEGACY,NEAR,MODELS,PLANS,SEEDS,
                   best,freeze,forecast,mirror_gap,predict,read,score,sha,targets)
import evaluate
sys.path.append(str(NEAR))
from measurement import measure

POSE_METHODS=("raw","both","symmetric","side","symmetric_command","side_command","wrong_side")


def seal():
    forecast.OUT=OUT
    oldseal=read(OLD/"sealed-choices.json")
    frozen=dict(oldseal["frozen"])
    for n,h in frozen.items():
        assert sha(ROOT/n)==h,n
    sources=[OLD/"sealed-choices.json",NEAR/"results.json",LEGACY/"model.json",NEAR/"measurement.py"]
    sources.extend(OLD/"rollouts/results"/f"{i}-{p}-0"/"result.json" for i in range(4800,4816) for p in PLANS)
    sources.extend(HERE/n for n in ("weights.json","development-folds.json","model.py","protocol.md","package.py","study.py","run_outcomes.py"))
    sources.extend((OUT/"code").glob("*.py"))
    for phase in ("stage","batch1","batch2"):
        d=OUT/phase
        for n,h in read(d/"source.json").items():
            assert sha(d/n)==h
            sources.append(d/n)
        sources.extend([d/"source.json",d/"slots.json"])
    assert sha(HERE/"protocol.md")==sha(OUT/"code/protocol.md")
    for p in sources:
        frozen[str(p.relative_to(ROOT))]=sha(p)
    w=read(HERE/"weights.json")
    assert w["train_ids"]==list(range(4800,4816))
    oldmodel=read(LEGACY/"model.json")
    rows=[predict(forecast.predict(i,oldmodel),w["weights"]) for i in STARTS]
    freeze(OUT/"sealed-choices.json",dict(frozen=frozen,rows=rows))
    print(sha(OUT/"sealed-choices.json"))
    for e in rows:
        print(e["origin"],*[e["choices"][m] for m in ("symmetric","side","side_command","direct_binary","direct_margin")])


def link_results():
    combined=OUT/"rollouts/results";combined.mkdir(parents=True,exist_ok=True)
    for n in (1,2):
        batch=OUT/f"batch{n}"
        assigned=read(batch/"slots.json")
        assert read(batch/"results/finished.json")==assigned
        for i,p,rep in assigned:
            name=f"{i}-{p}-{rep}"
            source=(batch/"results"/name).resolve()
            link=combined/name
            if not link.exists():
                link.symlink_to(source,target_is_directory=True)
            assert link.resolve()==source


def compare(rows,m,b):
    gains=[int(r["success"][r["choices"][m]])-int(r["success"][r["choices"][b]]) for r in rows]
    return dict(switches=sum(r["choices"][m]!=r["choices"][b] for r in rows),
                fixes=gains.count(1),breaks=gains.count(-1),net=sum(gains))


def assess(i,e):
    stage=OUT/"stage/results"/f"{i}-start-0"
    assert i==e["origin"]
    for n,h in e["inputs"].items():
        assert sha(stage/n)==h
    routes,cmd=zip(*(evaluate.verify_route(i,p,stage,e) for p in PLANS))
    np.testing.assert_array_equal(cmd[0][32:],cmd[1][32:])
    assert not np.array_equal(cmd[0][:32],cmd[1][:32])
    pos,aux=targets(routes,e["sign"])
    ground=np.array([r["endpoint"]["truth"] for r in routes])
    choices=e["choices"].copy()
    post=e["initial"][2]
    choices["true_pose"]=best({p:score(v,post) for p,v in zip(PLANS,ground)}) if post is not None else "tight"
    y,radians=forecast.block(routes[0]["initial"]["truth"],e["sign"])[1:]
    success={p:r["success"] for p,r in zip(PLANS,routes)}
    facts={p:measure(OUT/"rollouts/results"/f"{i}-{p}-0/clearance.npz",r) for p,r in zip(PLANS,routes)}
    for p in PLANS:
        f=facts[p]
        assert success[p]==(f["first_contact_step"] is None and not f["off_table"] and f["finish_mm"]>0 and f["final_lane_mm"]>0)
    for s in e["samples"]:
        for p,h in zip(PLANS,s["image_hashes"]):
            assert sha(OUT/f"predict{2+i%2}"/f"{i}-{p}-{s['seed']}.npz")==h
    if e["samples"]:
        for m in POSE_METHODS:
            sc=np.mean([[score(v,post) for v in s["poses"][m]] for s in e["samples"]],axis=0)
            np.testing.assert_allclose(sc,e["scores"][m],rtol=0,atol=1e-12)
            assert choices[m]==best(dict(zip(PLANS,sc)))
    return dict(origin=i,side=e["sign"],heading_deg=float(np.rad2deg(radians)),offset_mm=1000*y,
                separation_mm=1000*(y-e["sign"]*routes[0]["post"][1]),success=success,choices=choices,
                actual_wide_y_mm=1000*pos[1,1],physical=facts,
                aux_actual=aux.tolist(),aux_predicted=e.get("contact_predictions",{}),
                readable=sum(sum(s["readable"]) for s in e["samples"]),
                errors={m:evaluate.accuracy(e["samples"],ground,m) for m in POSE_METHODS} if e["samples"] else {})


def grade():
    evaluate.OUT=OUT
    bank=read(OUT/"sealed-choices.json");receipt=read(OUT/"rollout-receipt.json")
    assert receipt["seal_sha256"]==sha(OUT/"sealed-choices.json")
    for n,h in bank["frozen"].items():
        assert sha(ROOT/n)==h,n
    assert read(OUT/"rollout-status.json")==[0,0] and read(OUT/"forecast-status.json")==[0,0]
    for gpu in (2,3):
        trace=read(OUT/f"predict{gpu}/calls.json")
        assert trace==[dict(seed=s,steps=5,frames=5 if s==195 else 6) for i in STARTS[gpu-2::2] for s in (195,*SEEDS,*SEEDS)]
    link_results()
    rows=[assess(i,e) for i,e in zip(STARTS,bank["rows"],strict=True)]
    pairs=[]
    for k in range(0,len(rows),2):
        a,b=rows[k:k+2];ea,eb=bank["rows"][k:k+2]
        assert (a["side"],b["side"])==(-1,1)
        np.testing.assert_allclose([a[n] for n in ("heading_deg","offset_mm","separation_mm")],
                                   [b[n] for n in ("heading_deg","offset_mm","separation_mm")],atol=.05,rtol=0)
        actual=a["actual_wide_y_mm"]-b["actual_wide_y_mm"]
        pairs.append(dict(starts=[a["origin"],b["origin"]],angle=a["heading_deg"],actual=actual,
                          predicted={m:mirror_gap(ea,eb,m) for m in POSE_METHODS} if ea["samples"] and eb["samples"] else {}))
    methods=list(rows[0]["choices"])
    wins={m:sum(r["success"][r["choices"][m]] for r in rows) for m in methods}
    informative=[r for r in rows if len(set(r["success"].values()))==2]
    counts=Counter("both" if all(r["success"].values()) else next((p for p,k in r["success"].items() if k),"neither") for r in rows)
    auxrows=[r for r in rows if r["aux_predicted"]]
    aux_errors={m:np.mean([abs(np.array(r["aux_predicted"][m])-np.array(r["aux_actual"])) for r in auxrows],axis=(0,1)).tolist()
                for m in ("sym_contact","side_contact")} if auxrows else {}
    mirrors={m:float(np.mean([abs(q["actual"]-q["predicted"][m]) for q in pairs if q["predicted"]]))
             for m in POSE_METHODS} if any(q["predicted"] for q in pairs) else {}
    errs={m:{k:float(np.mean([r["errors"][m][k] for r in rows if r["errors"]])) for k in ("absolute_mm","difference_mm")} for m in POSE_METHODS} if any(r["errors"] for r in rows) else {}
    summary=dict(completions=wins,patterns=dict(counts),ceiling=len(rows)-counts["neither"],readable=sum(r["readable"] for r in rows),
                 mirror_mae_mm=mirrors,pose_errors=errs,aux_errors=aux_errors,
                 sole_winners={m:{p:sum(r["success"][p] and r["choices"][m]==p for r in informative) for p in PLANS} for m in methods},
                 side_vs={m:compare(rows,"side",m) for m in methods if m!="side"})
    freeze(HERE/"results.json",dict(receipt=receipt,summary=summary,pairs=pairs,rows=rows))
    print(summary)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["seal","grade"])
    (seal if p.parse_args().action=="seal" else grade)()
