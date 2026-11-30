"""Seal the pre-action rankings, then audit physical outcomes and both directions of choice."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
from measurement import measure
from package import HERE,ROOT,OUT,STARTS,sha

PREVIOUS=HERE.with_name("paired_push_prediction_2026-11-25")
sys.path.insert(0,str(PREVIOUS))
import evaluate
import forecast
from forecast import ALL,METHODS,PLANS,SEEDS,best,freeze,read,score
from explain import margins


def seal():
    archive=read(ROOT/"outputs"/PREVIOUS.name/"sealed-choices.json")
    frozen=dict(archive["frozen"])
    for rel,h in frozen.items():
        assert sha(ROOT/rel)==h,rel
    model=read(PREVIOUS/"model.json")
    assert model["development"]==list(range(4500,4508))
    forecast.OUT=OUT
    rows=[forecast.predict(i,model) for i in STARTS]
    # Secondary comparator prompted by the two archived opposite winners.
    # Record it after starting-view inspection, before any physical outcome.
    for row in rows:
        row["angle_control_choice"]="wide" if "features" in row and row["features"][2]<0 else "tight"
    files=[HERE/f for f in ("protocol.md","package.py","study.py","measurement.py")]
    for phase in ("stage","rollouts"):
        d=OUT/phase
        for name,h in read(d/"source.json").items():
            assert sha(d/name)==h
            files.append(d/name)
        files.append(d/"source.json")
    files.extend((OUT/"code").glob("*.py"))
    assert sha(HERE/"protocol.md")==sha(OUT/"code/protocol.md")
    for p in files:
        frozen[str(p.relative_to(ROOT))]=sha(p)
    freeze(OUT/"sealed-choices.json",dict(frozen=frozen,rows=rows))
    print(sha(OUT/"sealed-choices.json"))
    for e in rows:
        print(e["origin"],*[e["choices"][m] for m in ("both","command","command_fit","direct")])


def matched(rows,baseline):
    delta=[int(r["completed"]["both"])-int(r["completed"][baseline]) for r in rows]
    return dict(changed=sum(r["choices"]["both"]!=r["choices"][baseline] for r in rows),
                fixed=delta.count(1),broken=delta.count(-1),net=sum(delta))


def check_choices(entry):
    for s in entry["samples"]:
        for p,h in zip(PLANS,s["image_hashes"]):
            assert sha(OUT/f"predict{2+entry['origin']%2}"/f"{entry['origin']}-{p}-{s['seed']}.npz")==h
    if entry["samples"]:
        for method in METHODS:
            scores=np.mean([[score(m,entry["initial"][2]) for m in s["poses"][method]] for s in entry["samples"]],axis=0)
            np.testing.assert_allclose(scores,entry["scores"][method],atol=1e-12,rtol=0)
            assert best(dict(zip(PLANS,scores)))==entry["choices"][method]


def evaluate_start(i,entry):
    assert i==entry["origin"]
    stage=OUT/"stage/results"/f"{i}-start-0"
    for name,h in entry["inputs"].items():
        assert sha(stage/name)==h
    check_choices(entry)
    routes,commands=zip(*(evaluate.verify_route(i,p,stage,entry) for p in PLANS))
    np.testing.assert_array_equal(commands[0][32:],commands[1][32:])
    assert not np.array_equal(commands[0][:32],commands[1][:32])
    np.testing.assert_array_equal(routes[0]["post"],routes[1]["post"])
    sign=entry["sign"]
    idx=i-STARTS[0]
    assert sign==(1 if idx&1 else -1)
    angle=(1 if idx&2 else -1)*(20 if idx&8 else 18)
    sep=23.5 if idx&4 else 16.5
    _,y,yaw=forecast.block(routes[0]["initial"]["truth"],sign)
    np.testing.assert_allclose([1000*y,1000*(y-sign*routes[0]["post"][1])],[39,sep],atol=.1,rtol=0)
    assert abs(np.rad2deg(yaw)-angle)<.25
    truth=np.array([r["endpoint"]["truth"] for r in routes])
    post=entry["initial"][2]
    choices=dict(entry["choices"])
    choices["angle_rule"]=entry["angle_control_choice"]
    assert choices["angle_rule"]==("wide" if "features" in entry and entry["features"][2]<0 else "tight")
    choices["true_pose"]=best({p:score(m,post) for p,m in zip(PLANS,truth)}) if post is not None else "tight"
    choices["true_scene"]=best({p:score(m,routes[0]["post"]) for p,m in zip(PLANS,truth)})
    success={p:r["success"] for p,r in zip(PLANS,routes)}
    won=[p for p,w in success.items() if w]
    pattern=won[0] if len(won)==1 else ("both" if won else "neither")
    facts={}
    for j,(p,r) in enumerate(zip(PLANS,routes)):
        path=OUT/"rollouts/results"/f"{i}-{p}-0"/"clearance.npz"
        f=measure(path,r)
        reproduced=f["first_contact_step"] is None and not f["off_table"] and f["final_lane_mm"]>0 and f["finish_mm"]>0
        assert reproduced==success[p]
        if entry["samples"]:
            per_seed=[margins(s["poses"]["both"][j],post) for s in entry["samples"]]
            f["forecast_margins_mm"]={k:float(np.mean([a[k] for a in per_seed])) for k in per_seed[0]}
        f["true_pose_margins_mm"]=margins(truth[j],post) if post is not None else {}
        facts[p]=f
    buffer={p:facts[p]["smallest_margin_mm"] for p in PLANS}
    return dict(origin=i,side="left" if sign==1 else "right",angle_deg=angle,separation_mm=sep,
                actual_offset_mm=1000*y,actual_heading_deg=float(np.rad2deg(yaw)),pattern=pattern,
                success=success,choices=choices,completed={m:success[p] for m,p in choices.items()},
                physical=facts,scores=entry["scores"],higher_margin=best(buffer),
                margin_wide_minus_tight_mm=buffer["wide"]-buffer["tight"],
                readable=sum(sum(s["readable"]) for s in entry["samples"]),
                errors={m:evaluate.accuracy(entry["samples"],truth,m) for m in METHODS} if entry["samples"] else {})


def clearance_table(rows):
    columns=["start","bypass_side","heading_deg","block_post_lateral_separation_mm","plan","forecast_choice","success",
             "closest_post_mm","first_contact_step","final_lane_mm","min_lane_over_path_mm","finish_line_mm","smallest_margin_mm",
             "predicted_post_mm","predicted_lane_mm","predicted_finish_line_mm"]
    with (HERE/"clearances.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(columns)
        for r in rows:
            for p in PLANS:
                q=r["physical"][p]
                pred=q.get("forecast_margins_mm",{})
                writer.writerow([r["origin"],r["side"],r["angle_deg"],r["separation_mm"],p,r["choices"]["both"],
                                 r["success"][p],round(q["post_mm"],4),q["first_contact_step"],
                                 round(q["final_lane_mm"],4),round(q["min_lane_over_path_mm"],4),
                                 round(q["finish_mm"],4),round(q["smallest_margin_mm"],4),
                                 *[round(pred[k],4) if k in pred else None for k in ("post","lane","line")]])


def grade():
    evaluate.OUT=OUT
    bank=read(OUT/"sealed-choices.json")
    receipt=read(OUT/"rollout-receipt.json")
    assert receipt["seal_sha256"]==sha(OUT/"sealed-choices.json")
    for rel,h in bank["frozen"].items():
        assert sha(ROOT/rel)==h
    assert read(OUT/"forecast-status.json")==[0,0] and (OUT/"rollout-status.txt").read_text().strip()=="0"
    assert read(OUT/"rollouts/results/finished.json")==[[i,p,0] for i in STARTS for p in PLANS]
    for gpu in (2,3):
        expected=[dict(seed=s,steps=5,frames=5 if s==195 else 6) for i in STARTS[gpu-2::2] for s in (195,*SEEDS,*SEEDS)]
        assert read(OUT/f"predict{gpu}/calls.json")==expected
    rows=[evaluate_start(i,e) for i,e in zip(STARTS,bank["rows"],strict=True)]
    method_names=(*ALL,"angle_rule","true_pose","true_scene")
    counts={k:sum(r["pattern"]==k for r in rows) for k in (*PLANS,"both","neither")}
    correct={m:{p:sum(r["pattern"]==p and r["choices"][m]==p for r in rows) for p in PLANS} for m in method_names}
    accuracy={m:{k:float(np.mean([r["errors"][m][k] for r in rows if r["errors"]])) for k in ("absolute_mm","difference_mm")}
              for m in METHODS} if any(r["errors"] for r in rows) else {}
    summary=dict(starts=len(rows),executions=2*len(rows),forecasts=6*len(rows),readable=sum(r["readable"] for r in rows),
                 ceiling=len(rows)-counts["neither"],patterns=counts,correct_sole_winners=correct,
                 completions={m:sum(r["completed"][m] for r in rows) for m in method_names},
                 comparisons={m:matched(rows,m) for m in method_names if m!="both"},errors=accuracy)
    freeze(HERE/"results.json",dict(seal=receipt,summary=summary,rows=rows))
    clearance_table(rows)
    print(summary)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["seal","grade"])
    (seal if parser.parse_args().action=="seal" else grade)()
