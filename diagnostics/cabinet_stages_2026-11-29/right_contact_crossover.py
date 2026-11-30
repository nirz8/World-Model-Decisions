"""Compare exact diagonal replays and off-diagonal approach interventions."""
import numpy as np
from evaluate import HERE,OUTPUTS,read,dump
from late_evaluate import BANK,OPTIONS

base=OUTPUTS/"cabinet_grid_2026-11-29/results"
rows=[]
for c in read(HERE/"right-contact-crossover.json"):
    s=c["reset_seed"];settings=c["settings_from"];cid=c["seed"]
    root=base/str(cid)/str(s);meta=read(root/"continue/before.json");exact=s==settings
    pair={};winners=[];initial=None
    for p in OPTIONS:
        folder=root/p;r=read(folder/"result.json");a=read(folder/"arm-observation.json")
        assert r["sha"]==meta["sha"] and r["route"]==p
        t=r["trace"];start=t[0]
        if initial is None:initial=start
        assert initial==start and [v["t"] for v in t]==list(range(83))
        if exact:
            ref=read(BANK/str(s)/p/"result.json")
            assert r["sha"]==ref["sha"] and r["trace"]==ref["trace"] and r["first_success"]==ref["first_success"],(cid,p)
        openings=np.array([v["hinge"] for v in t])/(np.pi/2)
        hits=np.flatnonzero(openings>=.9)
        assert r["first_success"]==(0 if r["inherited"] else int(hits[0]) if len(hits) else None)
        coll=next((z for z in a["collisions"] if z["pairs"]),None)
        first=next((v["t"] for v in t if v["fridge"]),None)
        assert first==(coll["wrist_command"] if coll else None)
        at_choice=next(v for v in a["samples"] if v["command"]==212)
        assert at_choice["arm_joints"] and at_choice["link_xyz"] and len(a["samples"])==7
        if r["first_success"] is not None:winners.append(p)
        pair[p]=dict(first_success=r["first_success"],peak=r["peak"],opening32=float(openings[32]),
                     first_fridge=coll,bilateral32=all(any(f"finger{k}_" in n for n in t[32]["contacts"]) for k in (1,2)),
                     decision_arm_joints=at_choice["arm_joints"],decision_link_positions=at_choice["link_xyz"])
    rows.append(dict(cell=cid,reset=s,approach=settings,exact_diagonal=exact,winners=winners,
                     grip_plan=meta["original_choice"],opening_at_choice=initial["opening"],**pair))
def effects(key):
    result=[]
    for fixed in (6302,6313):
        a,b=[r for r in rows if r[key]==fixed]
        result.append(dict(fixed=fixed,winner_sets=[a["winners"],b["winners"]],
                      changed=a["winners"]!=b["winners"],opposite_sole=bool(len(a["winners"])==len(b["winners"])==1 and a["winners"]!=b["winners"])))
    return result
result=dict(native_resets=2,paired_cells=4,exact_historical_full_traces=4,
            varying_approach_at_fixed_reset=effects("reset"),varying_reset_at_fixed_approach=effects("approach"),records=rows)
dump(HERE/"right-contact-crossover-results.json",result)
print([(r["reset"],r["approach"],r["winners"]) for r in rows])
