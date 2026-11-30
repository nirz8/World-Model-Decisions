"""Independently reconstruct fitted midpoints and choice utility from the original traces."""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "outputs"


def read(path):
    return json.loads(path.read_text())


def evidence(i):
    historical = "side_contact_push_2026-11-25" if i < 5000 else "horizon_replication_2026-11-26"
    phase = "prepare" if i < 5000 else "trial"
    sources = [OUT/"contact_observation_2026-11-26"/f"{phase}{(1,4)[i%2]}"/"results"/f"{i}-tight-0",
               OUT/historical/"rollouts/results"/f"{i}-wide-0"]
    traces = [read(p/"result.json")["trace"] for p in sources]
    assert traces[0][:16] == traces[1][:16]
    positions = {t:np.array([trace[t-1]["block"][1]*(1 if i%2 else -1)*1000 for trace in traces])
                 for t in (48,96)}
    eligible = np.array([all(t["on"] and not t["hit"] for t in trace) and trace[-1]["min_x"]>.105
                         for trace in traces])
    success = {g: dict(zip(("tight","wide"), eligible & (abs(positions[96]-centre)<5)))
               for g,centre in (("inner",60),("outer",70))}
    return positions,success


def fit_one(train, row, target, spec):
    family, penalty, use_images = spec
    anchor = "observed_y" if "camera" in family else "initial_y"
    residual = target - np.array([r[anchor] for r in train])
    if family == "mean_travel":
        return row[anchor] + residual.mean()
    if family == "two_neighbours":
        data=np.array([r["neighbour"] for r in train])
        scales=np.where(data.std(axis=0)>1e-8, data.std(axis=0), 1)
        distance=(((data-row["neighbour"])/scales)**2).sum(axis=1)
        neighbours = [j for j in np.argsort(distance,kind="stable") if train[j]["side"]==row["side"]][:2]
        return row[anchor]+residual[neighbours].mean()
    fields=["geometry"]+[k for k in ("camera","hand") if k in family]+(["generated"] if use_images else [])
    matrix=np.array([np.concatenate([r[k] for k in fields]) for r in [*train,row]])
    mean=matrix[:-1].mean(axis=0)
    scale=matrix[:-1].std(axis=0)
    centered=(matrix-mean)/np.where(scale<1e-8,1,scale)
    intercept_matrix=np.column_stack((np.ones(len(matrix)),centered))
    extended=np.vstack((intercept_matrix[:-1],np.diag([0]+[penalty**.5]*len(mean))))
    coef=np.linalg.lstsq(extended,np.r_[residual,np.zeros(len(mean)+1)],rcond=None)[0]
    return row[anchor]+intercept_matrix[-1]@coef


def check_models(data, truth, split):
    primary = split=="primary"
    first=read(HERE/("primary-results.json" if primary else "grouped-results.json"))
    h=read(HERE/("horizon-grade.json" if primary else "horizon-grouped.json"))
    last=read(HERE/("tail-grade.json" if primary else "tail-grouped.json"))
    def folds(report,name):
        if primary:
            seal=read(HERE/name)
            return [dict(training=list(range(4900,4916)),selected=seal["selected"],held=list(range(5000,5032)))]
        return [dict(training=f.get("training",f.get("training_origins")),selected=f["selected"],
                     held=f.get("held",f.get("held_out"))) for f in report["folds"]]
    by_id=lambda report: {r["origin"]:r for r in report["rows"]}
    first_rows,h_rows,end_rows=map(by_id,(first,h,last))
    for stage,report,name in ((96,first,"sealed.json"),(48,h,"horizon-sealed.json")):
        for fold in folds(report,name):
            ids=fold["training"]
            assert not ({i//2 for i in ids} & {i//2 for i in fold["held"]})
            train=[data[i] for i in ids]
            target=np.array([truth[i][0][stage].mean() for i in ids])
            delta=np.array([(truth[i][0][96]-truth[i][0][48]).mean() for i in ids])
            design=np.array([r["x"] for r in train])
            beta=np.linalg.lstsq(np.vstack([design,np.diag([0,1,1,1,1,1])]),
                                 np.r_[delta,np.zeros(6)],rcond=None)[0]
            for i in fold["held"]:
                for method in ("forecast","direct","with_images"):
                    y=fit_one(train,data[i],target,fold["selected"][method])
                    if stage==48:
                        want=h_rows[i]["stage_pred_mm"][method]
                        np.testing.assert_allclose(end_rows[i]["tails"]["geometry"],data[i]["x"]@beta,atol=1e-8)
                    else:
                        key="forecast_contact_image_mid" if method=="with_images" else method+"_contact_updated"
                        want=first_rows[i]["midpoint_mm"][key]
                    np.testing.assert_allclose(y,want,atol=1e-8,rtol=0)


def verify_grades(report, truth):
    utility={}
    for r in report["rows"]:
        i=r["origin"]
        assert r["success"]==truth[i][1]
        np.testing.assert_allclose(r["finishes"],truth[i][0][96],atol=1e-10)
        for g,d in r["goals"].items():
            for m,(t,w) in d["scores_mm"].items():
                assert d["choices"][m]==("wide" if w>t else "tight")
            for m,p in d["choices"].items():
                utility.setdefault(m,{})[(i,g)]=int(truth[i][1][g][p])
    for m,records in utility.items():
        assert sum(records.values())==report["overall"]["methods"][m]["completions"]
    for k,v in report["comparisons"].items():
        if k=="generated vs direct midpoint, same geometry tail":
            a,b="forecast_contact_with_images_geometry","forecast_contact_direct_geometry"
        else:
            a,b=k.split(" vs ")
        for key,sign in (("fixes",1),("losses",-1)):
            assert v[key]==[list(cell) for cell in utility[a] if utility[a][cell]-utility[b][cell]==sign]


def main():
    data={r["origin"]:r for r in read(HERE/"observations.json")}
    truth={i:evidence(i) for i in data}
    for split in ("primary","grouped"):
        check_models(data,truth,split)
    for name in ("primary-results","grouped-results","horizon-grade","horizon-grouped","tail-grade","tail-grouped"):
        verify_grades(read(HERE/(name+".json")),truth)
    # Recompute the principal fixed-scorer comparisons directly from each saved forecast sample.
    for row in read(HERE/"tail-sealed.json")["rows"]:
        for name,values in row["predictions_mm"].items():
            for goal,centre in (("inner",60),("outer",70)):
                scores=[np.mean([min(post,line,y-(centre-5),centre+5-y) for post,line,y in samples])
                        for samples in zip(*values)]
                np.testing.assert_allclose(scores,row["goals"][goal]["scores_mm"][name],atol=1e-9,rtol=0)
    print("Reconstructed 96 trajectories, 192 route–goal outcomes, both training splits, fitted midpoints and drift.")
    print("All six result tables, paired fixes and losses, and the sealed final score pairs passed.")


if __name__=="__main__":
    main()
