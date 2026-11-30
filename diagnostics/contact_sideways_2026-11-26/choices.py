"""Replay both choosers with camera or physical sideways displacement during contact."""
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
CONTACT = HERE.with_name("contact_observation_2026-11-26")
sys.path.insert(0, str(CONTACT))
import experiment as study
from evidence import transform


def substitute(row):
    i = row["origin"]
    trace = study.read(study.probe_dir(i)/"prefix.json")["trace"]
    assert [t["t"] for t in trace] == list(range(1,17))
    positions = [(1 if i%2 else -1)*1000*t["block"][1] for t in trace]
    history = row["history"].copy()
    history[[1,3]] = [positions[15]-positions[11], positions[15]-positions[13]]
    np.testing.assert_array_equal(history[[0,2]],row["history"][[0,2]])
    return {**row,"history":history}


def compare(rows, k, ref, method, ref_method):
    packed=[]
    for r in rows:
        goals={}
        for g,goal in r["goals"].items():
            goals[g] = dict(success=goal["success"],choices=dict(
                a=goal["variants"][k]["choices"][method], b=goal["variants"][ref]["choices"][ref_method]))
        packed.append(dict(origin=r["origin"],goals=goals))
    return study.compare(packed,"a","b")


def main():
    prior = study.read(study.SEAL)
    grades = study.read(CONTACT/"results.json")
    assert grades["seal_sha256"] == study.sha(study.SEAL)
    for key,h in {**prior["sources"],**prior["dev_input_hashes"]}.items():
        assert study.sha(study.ROOT/key)==h,key
    archive = study.archive_rows()
    design = study.read(study.SHIFT/"development.json")
    train,test = ([study.read_case(i,archive[i],design) for i in ids] for ids in (study.DEV,study.TEST))
    physical_train,physical_test = ([substitute(r) for r in data] for data in (train,test))
    for r in test:
        s=prior["test"][str(r["origin"])]
        np.testing.assert_array_equal(r["history"],s["contact"])
        assert r["input_hashes"]==s["input_hashes"] and r["external_hashes"]==s["external_hashes"]
    a,b,orig_norm=study.standardized(train,test)
    a2,b2,new_norm=study.standardized(physical_train,physical_test)
    assert orig_norm==prior["normalization"]
    eval_sub=transform(physical_test,np.array(orig_norm["mean"]),np.array(orig_norm["scale"]))
    variants={"camera":(a,b),"frozen":(a,eval_sub),"matched":(a2,b2)}
    out={}
    for cohort,methods in (("live",study.LIVE),("exact",study.EXACT)):
        y=np.stack([study.physical(i,cohort=="exact")[0] for i in study.DEV])
        rows=[dict(origin=r["origin"],camera_history=r["history"].tolist(),physical_history=p["history"].tolist(),
                   goals={g:dict(success=dict(grades[cohort]["rows"][j]["goals"][g]["success"]),variants={})
                          for g in ("inner","outer")}) for j,(r,p) in enumerate(zip(test,physical_test))]
        means={}
        for variant,(zt,zv) in variants.items():
            vals,weights=study.fit_apply(methods,train,test,y,zt,zv)
            if variant in ("camera","frozen"):
                np.testing.assert_allclose([weights[m][0][0] for m in methods],
                                           [prior["models"][cohort][m][0][0] for m in methods])
                for m in methods:
                    np.testing.assert_array_equal(weights[m],prior["models"][cohort][m])
            if cohort=="exact":
                study.matched_archive(train,test,y,zt,zv,vals)
            errors={}
            for row,pred,record in zip(rows,vals,grades[cohort]["rows"],strict=True):
                assert row["origin"]==record["origin"]
                saved=prior["test"][str(row["origin"])]
                scores=study.choices(pred)
                for m,est in pred.items():
                    target=np.array([record["physical"][p]["y_mm"] for p in study.PLANS])
                    errors.setdefault(m,[]).extend(abs(est.mean(axis=0)[:,2]-target).tolist())
                for g,sc in scores.items():
                    if variant=="camera":
                        assert sc["choices"]==saved[cohort][g]["choices"]
                        for m in sc["choices"]:
                            np.testing.assert_allclose(sc["scores_mm"][m],saved[cohort][g]["scores_mm"][m],atol=1e-9,rtol=0)
                    row["goals"][g]["variants"][variant]=sc
            means[variant]={m:float(np.mean(v)) for m,v in errors.items()}
        contrasts={}
        baselines={"direct_contact":"direct_start","forecast_contact":"forecast_start"}
        if cohort=="live":
            baselines["forecast_same_images_contact"]="forecast_start"
        else:
            baselines.update(direct_frozen_contact="direct_frozen",forecast_frozen_contact="forecast_frozen")
        for variant in ("frozen","matched"):
            contrasts[variant]={}
            for m,start in baselines.items():
                v={"vs_camera":compare(rows,variant,"camera",m,m),"vs_start":compare(rows,variant,"camera",m,start)}
                if m=="forecast_contact" and cohort=="live":
                    v["vs_same_images_no_features"]=compare(rows,variant,"camera",m,"forecast_new_images")
                contrasts[variant][m]=v
        counts={k:{m:sum(g["success"][g["variants"][k]["choices"][m]] for r in rows for g in r["goals"].values())
                   for m in rows[0]["goals"]["inner"]["variants"][k]["choices"]} for k in variants}
        out[cohort]=dict(completed=counts,attainable=grades[cohort]["attainable"],comparisons=contrasts,
                         terminal_y_mae_mm=means,rows=rows)
        print(cohort,counts,flush=True)
    study.freeze(HERE/"choice-results.json",dict(contact_seal=study.sha(study.SEAL),
                 source_results=study.sha(CONTACT/"results.json"),protocol=study.sha(HERE/"protocol.md"),
                 camera_normalization=orig_norm,physical_normalization=new_norm,**out))


if __name__=="__main__":
    main()
