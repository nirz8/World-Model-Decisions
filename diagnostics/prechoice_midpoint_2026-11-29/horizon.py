"""Forecast the image horizon before branching, then apply one fixed finish projection."""
import argparse
import numpy as np

from predict import HERE, group, label_map, midpoints, original_predictions, select, study
from evaluate_midpoints import actual, paired, stratum, summarize


def horizon_labels(ids):
    labels = label_map(ids)
    stages = {i:a.copy() for i,a in labels.items()}
    for i in ids:
        for j,p in enumerate(study.PLANS):
            t = study.read(study.path_for(i,p,False)/"result.json")["trace"][47]
            assert t["t"]==48
            stages[i][j,2] = (1 if i%2 else -1)*1000*t["block"][1]
    return labels, stages


def cues(rows):
    return dict(camera=np.array([r["observed_y"] for r in rows]),
                cosmos=np.array([np.mean(r["anchors"]["16"],axis=(0,1))[2] for r in rows]))


def recenter(arr, midpoint):
    result=arr.copy()
    result[:,:,2] += midpoint - arr[:,:,2].mean()
    np.testing.assert_allclose(np.diff(result[:,:,2],axis=1),np.diff(arr[:,:,2],axis=1),atol=1e-9)
    return result


def fit(train,test,finish,stages):
    labels = np.stack([finish[r["origin"]] for r in train])
    target = np.array([stages[r["origin"]][:,2].mean() for r in train])
    tail = float(np.mean(labels[:,:,2].mean(axis=1)-target))
    chosen,_ = select(train,{r["origin"]:stages[r["origin"]] for r in train})
    methods = {name:midpoints(train,test,target,spec) for name,spec in chosen.items()}
    observed_train, observed_test = cues(train),cues(test)
    for name,vals in observed_test.items():
        methods[name+"_raw"] = vals
        methods[name+"_offset"] = vals + (target-observed_train[name]).mean()
    originals = original_predictions(train,test,labels)
    rows=[]
    for j,(r,base) in enumerate(zip(test,originals,strict=True)):
        preds = dict(base)
        for m,values in methods.items():
            for chooser in ("forecast","direct"):
                preds[chooser+"_"+m+"_48"]=recenter(base[chooser+"_contact"],values[j]+tail)
        rows.append(dict(origin=r["origin"],tail_mm=tail,stage_pred_mm={m:float(v[j]) for m,v in methods.items()},
                         midpoint_mm={m:float(v[:,:,2].mean()) for m,v in preds.items()},
                         base_components={k:base[k].tolist() for k in ("forecast_contact","direct_contact")},
                         goals=study.choices(preds)))
    return dict(training=[r["origin"] for r in train], selected=chosen, rows=rows)


def evaluate(pack,finishes,stages):
    rows=[]
    for row in pack:
        i=row["origin"]
        h=float(stages[i][:,2].mean())
        y,success=actual(i)
        np.testing.assert_allclose(y,finishes[i][:,2])
        midpoints=dict(row["midpoint_mm"])
        controls={}
        for m,mid in (("actual48",h+row["tail_mm"]),("actual96",np.mean(y))):
            for base,arr in row["base_components"].items():
                key=base+"_"+m
                controls[key]=recenter(np.asarray(arr),mid)
                midpoints[key]=float(mid)
        extra = study.choices(controls)
        goals = {g:{field:{**vals,**extra[g][field]} for field,vals in data.items()}
                 for g,data in row["goals"].items()}
        rows.append(dict(origin=i,finishes=y,stage_true_mm=h,success=success,goals=goals,midpoint_mm=midpoints,
                         stage_pred_mm=row["stage_pred_mm"],tail_mm=row["tail_mm"]))
    rng=np.random.default_rng(291126)
    blocks=[]
    groups={}
    for s in dict.fromkeys(stratum(r["origin"]) for r in rows):
        idx=[j for j,r in enumerate(rows) if stratum(r["origin"])==s]
        groups[s]=summarize([rows[j] for j in idx])
        pairs=np.array(idx).reshape(-1,2)
        assert all(group(rows[a])==group(rows[b]) for a,b in pairs)
        blocks.append(pairs[rng.integers(len(pairs),size=(20000,len(pairs)))].reshape(20000,-1))
    draws=np.column_stack(blocks)
    comparisons={}
    for before,after in (("forecast_cosmos_raw_48","forecast_forecast_48"),
                         ("forecast_cosmos_offset_48","forecast_forecast_48"),
                         ("forecast_camera_offset_48","forecast_forecast_48"),
                         ("forecast_contact","forecast_forecast_48"),("forecast_start","forecast_forecast_48"),
                         ("direct_contact","direct_direct_48"),("direct_start","direct_direct_48"),
                         ("forecast_direct_48","forecast_with_images_48"),
                         ("forecast_forecast_48","forecast_contact_actual48")):
        comparisons[f"{after} vs {before}"]=paired(before,after,rows,draws)
    errors={m:float(np.mean([abs(r["stage_pred_mm"][m]-r["stage_true_mm"]) for r in rows]))
            for m in rows[0]["stage_pred_mm"]}
    return dict(overall=summarize(rows),groups=groups,stage_mae_mm=errors,comparisons=comparisons,rows=rows)


def main(phase):
    data=study.read(HERE/"observations.json")
    primary=study.read(HERE/"sealed.json")
    assert study.sha(HERE/"observations.json")==primary["digests"]["observations.json"]
    if phase=="seal":
        train=[r for r in data if r["origin"] in study.DEV]
        test=[r for r in data if r["origin"] in study.TEST]
        output=fit(train,test,*horizon_labels(study.DEV))
        for row,old in zip(output["rows"],primary["rows"],strict=True):
            assert row["origin"]==old["origin"]
            for g,v in row["goals"].items():
                for base in row["base_components"]:
                    assert v["scores_mm"][base]==old["goals"][g]["scores_mm"][base]
        output["digests"]={p:study.sha(HERE/p) for p in ("horizon_protocol.md","horizon.py","sealed.json")}
        study.freeze(HERE/"horizon-sealed.json",output)
        print("Sealed horizon comparison.",output["selected"],flush=True)
        return
    sealed=study.read(HERE/"horizon-sealed.json")
    assert all(study.sha(HERE/k)==v for k,v in sealed["digests"].items())
    if phase=="grade":
        output=evaluate(sealed["rows"],*horizon_labels(study.TEST))
    else:
        labels,stages=horizon_labels(study.DEV+study.TEST)
        predictions=[]
        folds=[]
        for key in sorted(set(map(group,data))):
            train=[r for r in data if group(r)!=key]
            test=[r for r in data if group(r)==key]
            result=fit(train,test,*[{r["origin"]:bank[r["origin"]] for r in train} for bank in (labels,stages)])
            folds.append(dict(held=[r["origin"] for r in test],training=result["training"],selected=result["selected"]))
            predictions.extend(result["rows"])
        output=evaluate(predictions,labels,stages)
        output["folds"]=folds
    output["seal_sha"]=study.sha(HERE/"horizon-sealed.json")
    study.freeze(HERE/f"horizon-{phase}.json",output)
    print(phase,output["stage_mae_mm"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=("seal","grade","grouped"))
    main(p.parse_args().phase)
