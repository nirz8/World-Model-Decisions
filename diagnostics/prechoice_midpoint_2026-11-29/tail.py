"""Keep the forecast at step 48 fixed and change only the subsequent displacement."""
import argparse
import numpy as np

from predict import HERE, group, study
from horizon import fit, horizon_labels, recenter
from evaluate_midpoints import grade_rows, paired, stratum, summarize


def project(train,test,ends,stages,previous):
    ids=[r["origin"] for r in train]
    assert previous["training"]==ids
    motion=np.array([(ends[i][:,2]-stages[i][:,2]).mean() for i in ids])
    x=np.array([r["x"] for r in train])
    w=np.array(study.ridge(x,motion)).ravel()
    by_side={side:motion[[r["side"]==side for r in train]].mean() for side in (-1,1)}
    rows=[]
    for r,old in zip(test,previous["rows"],strict=True):
        assert r["origin"]==old["origin"]
        np.testing.assert_allclose(old["tail_mm"],motion.mean())
        tails=dict(mean=float(motion.mean()),side=float(by_side[r["side"]]),geometry=float(r["x"]@w))
        preds={}
        for base,values in old["base_components"].items():
            a=np.asarray(values)
            preds[base]=a
            for head in ("forecast","direct","with_images","cosmos_offset","cosmos_raw"):
                for tail,dist in tails.items():
                    preds[f"{base}_{head}_{tail}"]=recenter(a,old["stage_pred_mm"][head]+dist)
        goals=study.choices(preds)
        for g,d in old["goals"].items():
            for name in ("direct","forecast"):
                np.testing.assert_allclose(goals[g]["scores_mm"][f"{name}_contact_{name}_mean"],
                                           d["scores_mm"][f"{name}_{name}_48"],rtol=0,atol=1e-9)
        rows.append(dict(origin=r["origin"],predictions_mm={k:a.tolist() for k,a in preds.items()},
                         goals=goals,tails=tails,heads=old["stage_pred_mm"],
                         start_choices={g:{k:d["choices"][k] for k in ("direct_start","forecast_start")}
                                        for g,d in old["goals"].items()},
                         start_midpoints={k:old["midpoint_mm"][k] for k in ("direct_start","forecast_start")}))
    return rows


def evaluate(raw,ends,stages):
    graded=grade_rows(raw)
    for r,old in zip(graded,raw,strict=True):
        i=r["origin"]
        stage=stages[i][:,2].mean()
        finish=ends[i][:,2].mean()
        r.update(tails=old["tails"],true_tail=float(finish-stage),stage_true_mm=float(stage),
                 stage_pred_mm=old["heads"])
        r["midpoint_mm"].update(old["start_midpoints"])
        oracle={}
        for chooser in ("forecast","direct"):
            base=chooser+"_contact"
            a=np.array(old["predictions_mm"][base])
            for key,mid in (
                    *[(f"true48_{k}",stage+v) for k,v in r["tails"].items()],
                    ("pred48_actual_tail",old["heads"][chooser]+finish-stage), ("actual_finish",finish)):
                name=f"{base}_{key}"
                oracle[name]=recenter(a,mid)
                r["midpoint_mm"][name]=float(mid)
        for g,z in study.choices(oracle).items():
            r["goals"][g]["choices"].update(old["start_choices"][g])
            for field in z:
                r["goals"][g][field].update(z[field])
    groups={}
    chunks=[]
    rng=np.random.default_rng(291126)
    for name in dict.fromkeys(stratum(r["origin"]) for r in graded):
        ids=[j for j,r in enumerate(graded) if stratum(r["origin"])==name]
        groups[name]=summarize([graded[j] for j in ids])
        blocks=np.array(ids).reshape(-1,2)
        chunks.append(blocks[rng.integers(len(blocks),size=(20000,len(blocks)))].reshape(20000,-1))
    draws=np.column_stack(chunks)
    comparisons={}
    for c in ("forecast","direct"):
        m=c+"_contact_"+c
        for b,a in ((m+"_mean",m+"_side"),(m+"_mean",m+"_geometry"),(c+"_contact",m+"_geometry"),
                    (c+"_start",m+"_geometry"),(c+"_contact_true48_mean",c+"_contact_true48_geometry"),
                    (c+"_contact_cosmos_offset_geometry",m+"_geometry")):
            comparisons[f"{a} vs {b}"]=paired(b,a,graded,draws)
    comparisons["generated vs direct midpoint, same geometry tail"]=paired(
        "forecast_contact_direct_geometry","forecast_contact_with_images_geometry",graded,draws)
    return dict(overall=summarize(graded),subgroups=groups,rows=graded,comparisons=comparisons)


def main(phase):
    data=study.read(HERE/"observations.json")
    primary=study.read(HERE/"horizon-sealed.json")
    if phase=="seal":
        train=[r for r in data if r["origin"] in study.DEV]
        test=[r for r in data if r["origin"] in study.TEST]
        rows=project(train,test,*horizon_labels(study.DEV),primary)
        digests={n:study.sha(HERE/n) for n in ("tail.py","tail_protocol.md","observations.json","horizon-sealed.json")}
        study.freeze(HERE/"tail-sealed.json",dict(rows=rows,training=primary["training"],digests=digests))
        print("Sealed all legal tail forecasts and choices.",flush=True)
        return
    seal=study.read(HERE/"tail-sealed.json")
    assert all(study.sha(HERE/n)==h for n,h in seal["digests"].items())
    if phase=="grade":
        output=evaluate(seal["rows"],*horizon_labels(study.TEST))
    else:
        ends,stages=horizon_labels(study.DEV+study.TEST)
        rows=[]
        for key in sorted(set(map(group,data))):
            train=[r for r in data if group(r)!=key]
            test=[r for r in data if group(r)==key]
            train_labels=[{r["origin"]:store[r["origin"]] for r in train} for store in (ends,stages)]
            original=fit(train,test,*train_labels)
            rows.extend(project(train,test,*train_labels,original))
        output=evaluate(rows,ends,stages)
    output["seal_sha"]=study.sha(HERE/"tail-sealed.json")
    study.freeze(HERE/f"tail-{phase}.json",output)
    print(phase,{k:v for k,v in output["overall"]["methods"].items() if k.startswith("forecast_contact_forecast_")})


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=("seal","grade","grouped"))
    main(p.parse_args().phase)
