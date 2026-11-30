"""Apply the frozen shifted-target methods to fresh forecasts, then grade both routes."""
import argparse
from collections import Counter
from pathlib import Path
import sys

import numpy as np

from package_run import HERE, LEGACY, OUT, ROOT, SHIFT, SIDE, STARTS, digest

sys.path.insert(0,str(SHIFT))
import study as shifted
import model
import evaluate
from development import TARGET_NAMES, array_choice, ceilings
from forecast import PLANS, SEEDS, freeze, read
sys.path.insert(0,str(HERE.with_name("near39_push_2026-11-25")))
from measurement import measure

SEAL = OUT / "sealed-choices.json"
COMPARISONS = (("side_tail","side"), ("side_tail","direct_components"), ("side_tail","direct_margin"),
               ("side_tail","side_command_tail"), ("side_tail","goal_lookup"), ("side_tail","symmetric_tail"),
               ("symmetric_tail","symmetric"), ("side","symmetric"), ("physical_finish","physical_early"))


def frozen_sources():
    for n,h in read(OUT/"frozen.json").items():
        assert digest(ROOT/n) == h, n
    for phase in ("stage","batch1","batch2"):
        for n,h in read(OUT/phase/"source.json").items():
            assert digest(OUT/phase/n) == h, (phase,n)


def initial_fallback(e, design):
    names = [m+suffix for m in shifted.BASES for suffix in ("","_tail")]
    goals = {}
    for g in TARGET_NAMES:
        choices = dict.fromkeys((*names,"direct_components","direct_margin","original","tight"),"tight")
        choices.update(wide="wide",goal_lookup=design["goal_lookup"][g])
        goals[g] = dict(scores_mm={}, choices=choices)
    return dict(origin=e["origin"],sign=e["sign"],post=e["initial"][2],goals=goals,drift_mm=None,
                predicted_y_mm={},readable=0)


def seal():
    frozen_sources()
    assert read(OUT/"forecast-status.json") == [0,0]
    assert read(OUT/"stage/results/finished.json") == [[i,"start",0] for i in STARTS]
    for gpu in (2,3):
        expected = [dict(seed=s,steps=5,frames=5 if s==195 else 6)
                    for _ in STARTS[gpu-2::2] for s in (195,*SEEDS,*SEEDS)]
        assert read(OUT/f"predict{gpu}/calls.json") == expected
    design = read(SHIFT/"development.json")
    assert design["selected"]["centres"] == [60,70] and design["selected"]["half_width"] == 5
    model.forecast.OUT = OUT
    base = read(LEGACY/"model.json")
    residual = read(SIDE/"weights.json")["weights"]
    rows = []
    for i in STARTS:
        entry = model.predict(model.forecast.predict(i,base),residual)
        entry["shifted"] = shifted.forecast_case(entry,design) if entry["samples"] else initial_fallback(entry,design)
        rows.append(entry)
    freeze(SEAL,dict(frozen_sha256=digest(OUT/"frozen.json"),code_sha256=digest(HERE/"replicate.py"),
                     target=design["selected"],rows=rows))
    print("Sealed",len(rows),"starts",digest(SEAL),flush=True)


def link_trials():
    links = OUT/"rollouts/results"
    links.mkdir(parents=True,exist_ok=True)
    slots = []
    for phase in ("batch1","batch2"):
        d = OUT/phase
        assigned = read(d/"slots.json")
        assert read(d/"results/finished.json") == assigned
        slots += assigned
        for i,p,k in assigned:
            name = f"{i}-{p}-{k}"
            dst = d/"results"/name
            link = links/name
            if not link.exists():
                link.symlink_to(Path("../..")/dst.relative_to(OUT),target_is_directory=True)
            assert link.resolve() == dst
    assert sorted(slots) == sorted([i,p,0] for i in STARTS for p in PLANS)


def cutoff(ok):
    return PLANS[int(ok[1])] if sum(ok) == 1 else None


def assess(entry, target):
    i = entry["origin"]
    prepared = entry["shifted"]
    stage = OUT/"stage/results"/f"{i}-start-0"
    for n,h in entry["inputs"].items():
        assert digest(stage/n) == h
    for s in entry["samples"]:
        for p,h in zip(PLANS,s["image_hashes"],strict=True):
            assert digest(OUT/f"predict{2+i%2}"/f"{i}-{p}-{s['seed']}.npz") == h
    records, commands = zip(*(evaluate.verify_route(i,p,stage,entry) for p in PLANS))
    np.testing.assert_array_equal(commands[0][32:],commands[1][32:])
    assert not np.array_equal(commands[0][:32],commands[1][:32])
    # Geometric score, exact marker-derived position, physical centre at 32 and 96.
    post = prepared["post"] if prepared["post"] is not None else records[0]["post"]
    early = np.array([shifted.early_geometry(r["endpoint"]["truth"],post,entry["sign"]) for r in records])
    xy = 1000*entry["sign"]*np.array([[r["trace"][j]["block"][1] for j in (31,95)] for r in records])
    physical = {p:measure(OUT/"rollouts/results"/f"{i}-{p}-0/clearance.npz",r) for p,r in zip(PLANS,records)}
    feasible = np.array([f["first_contact_step"] is None and not f["off_table"] and f["finish_mm"]>0
                         for f in physical.values()])
    for j,(p,r) in enumerate(zip(PLANS,records)):
        assert bool(feasible[j] and abs(xy[j,1])<75) == r["success"]
        np.testing.assert_allclose(75-abs(xy[j,1]),physical[p]["final_lane_mm"],rtol=0,atol=1e-10)
    goals = {}
    for g,c in zip(TARGET_NAMES,target["centres"]):
        w = target["half_width"]
        eligible32 = feasible & (abs(xy[:,0]-c)<w)
        eligible96 = feasible & (abs(xy[:,1]-c)<w)
        success = dict(zip(PLANS,eligible96.tolist()))
        scores = {"marker_early":shifted.margins(early,c,w),
                  "physical_early":np.minimum(early[:,0],w-abs(xy[:,0]-c)),
                  "physical_finish":np.minimum(early[:,0],w-abs(xy[:,1]-c))}
        choices = {**prepared["goals"][g]["choices"],**{m:array_choice(sc) for m,sc in scores.items()}}
        a,b = [int(success[choices[m]]) for m in ("physical_early","physical_finish")]
        before,after = cutoff(eligible32),cutoff(eligible96)
        goals[g] = dict(choices=choices,success=success,physical_scores_mm={m:v.tolist() for m,v in scores.items()},
                        physical_gain=b-a,strict_swap=before is not None and after is not None and before!=after,
                        eligible32=eligible32.tolist(),eligible96=eligible96.tolist())
    errors = {m:abs(np.asarray(pred)-xy[:,1]).tolist() for m,pred in prepared["predicted_y_mm"].items()}
    return dict(origin=i,group="balanced" if i<5016 else "enriched",goals=goals,physical=physical,
                y32_and_y96_mm=xy.tolist(),early_marker_y_mm=early[:,1].tolist(),
                early_y_absolute_error_mm={m:abs(np.asarray(prepared["predicted_y_mm"][m])-early[:,1]).tolist()
                                           for m in shifted.BASES if prepared["predicted_y_mm"]},
                final_y_absolute_error_mm=errors,readable=prepared["readable"])


def infer_case(g,m):
    return int(g["success"][g["choices"][m]])


def interval(groups):
    # Integer gains per mirror pair range from -4 to +4. Resample geometries
    # inside each fixed group, then convolve to obtain the pooled interval.
    prob = np.array([1.])
    count = 0
    for gains in groups:
        totals = np.asarray(gains).reshape(-1,2).sum(axis=1)
        one = np.bincount(totals+4,minlength=9)/len(totals)
        for _ in totals:
            prob = np.convolve(prob,one)
        count += len(totals)
    return ((np.searchsorted(prob.cumsum(),[.025,.975])-4*count)*100/(4*count)).tolist()


def contrast(rows, new, old):
    groups = {}
    fixes,breaks,switches = [],[],[]
    for r in rows:
        gain = 0
        for g,cell in r["goals"].items():
            key = [r["origin"],g]
            diff = infer_case(cell,new)-infer_case(cell,old)
            if cell["choices"][new]!=cell["choices"][old]:
                switches.append(key)
            if diff:
                (fixes if diff>0 else breaks).append(key)
            gain += diff
        groups.setdefault(r["group"],[]).append(gain)
    return dict(switches=switches,fixes=fixes,breaks=breaks,net=len(fixes)-len(breaks),
                paired95_pp=interval(groups.values()))


def describe(rows):
    ok = np.array([[[r["goals"][g]["success"][p] for p in PLANS] for g in TARGET_NAMES] for r in rows])
    methods = list(rows[0]["goals"]["inner"]["choices"])
    completion = {m:sum(infer_case(g,m) for r in rows for g in r["goals"].values()) for m in methods}
    successful = lambda g: any(g["success"].values())
    tracked = {"oracle_reversal":lambda g:g["physical_gain"]==1,
               "oracle_loss":lambda g:g["physical_gain"]==-1,"strict_swap":lambda g:g["strict_swap"],
               "other":lambda g:g["physical_gain"]!=1}
    subgroups = {}
    for name,criterion in tracked.items():
        subset = [(r["origin"],g,c) for r in rows for g,c in r["goals"].items() if criterion(c)]
        subgroups[name] = dict(cases=[[i,g] for i,g,_ in subset],attainable=sum(successful(c) for _,_,c in subset),
                               completed={m:sum(infer_case(c,m) for _,_,c in subset) for m in methods})
    errors = {}
    for field in ("early_y_absolute_error_mm","final_y_absolute_error_mm"):
        collected = [r[field] for r in rows if r[field]]
        errors[field] = {m:float(np.mean([v[m] for v in collected])) for m in collected[0]} if collected else {}
    return dict(starts=len(rows),ceilings=ceilings(ok),completed=completion,**errors,
                readable_images=sum(r["readable"] for r in rows),
                per_goal={g:dict(Counter("both" if all(c["success"].values()) else
                           next((p for p in PLANS if c["success"][p]),"neither") for c in [r["goals"][g] for r in rows]))
                          for g in TARGET_NAMES},
                goal_reversal_starts=[r["origin"] for r,truth in zip(rows,ok)
                                      if truth.sum(axis=1).tolist()==[1,1] and truth[0,0]!=truth[1,0]],
                subgroups=subgroups,contrasts={a+"_vs_"+b:contrast(rows,a,b) for a,b in COMPARISONS})


def grade():
    frozen_sources()
    sealed = read(SEAL)
    assert sealed["code_sha256"] == digest(HERE/"replicate.py") and sealed["frozen_sha256"] == digest(OUT/"frozen.json")
    assert read(OUT/"rollout-receipt.json")["seal_sha256"] == digest(SEAL)
    assert read(OUT/"rollout-status.json") == [0,0]
    assert tuple(e["origin"] for e in sealed["rows"]) == STARTS
    link_trials()
    evaluate.OUT = OUT
    rows = [assess(entry,sealed["target"]) for entry in sealed["rows"]]
    summary = {g:describe([r for r in rows if g=="all" or r["group"]==g]) for g in ("all","balanced","enriched")}
    hashes = {str(f.relative_to(ROOT)):digest(f) for i in STARTS for p in PLANS for f in
              (OUT/"rollouts/results"/f"{i}-{p}-0"/n for n in ("result.json","clearance.npz","commands.npy"))}
    freeze(HERE/"results.json",dict(seal_sha256=digest(SEAL),source_hashes=hashes,summary=summary,rows=rows))
    for g,v in summary.items():
        print(g,v["ceilings"],v["completed"],"horizon reversals",v["subgroups"]["oracle_reversal"]["cases"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=("seal","grade"))
    args=parser.parse_args()
    (seal if args.phase=="seal" else grade)()
