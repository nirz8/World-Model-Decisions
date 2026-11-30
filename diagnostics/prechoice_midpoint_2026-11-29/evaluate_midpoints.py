"""Score the sealed comparison and repeat the design with each mirror pair held out."""
import argparse
from collections import Counter
import numpy as np

from predict import HERE, study, predict, label_map, group


def stratum(i):
    if i < 5000:
        return "development"
    return "balanced" if i < 5016 else "enriched"


def actual(i):
    measured, _ = study.physical(i, False)
    success = {g:{} for g in ("inner","outer")}
    for j,p in enumerate(study.PLANS):
        trace = study.read(study.path_for(i,p,False)/"result.json")["trace"]
        y = (1 if i % 2 else -1) * 1000 * trace[-1]["block"][1]
        np.testing.assert_allclose(y,measured[j,2],atol=1e-10,rtol=0)
        eligible = all(t["on"] and not t["hit"] for t in trace) and trace[-1]["min_x"] > .105
        for g,c in (("inner",60),("outer",70)):
            success[g][p] = eligible and c-5 < y < c+5
    return measured[:,2].tolist(), success


def grade_rows(predictions):
    rows = []
    for row in predictions:
        i = row["origin"]
        finishes, success = actual(i)
        preds = {m:np.asarray(v) for m,v in row["predictions_mm"].items()}
        assert study.choices(preds) == row["goals"]
        rows.append(dict(origin=i, finishes=finishes, success=success, goals=row["goals"],
                         midpoint_mm={m:float(a[:,:,2].mean()) for m,a in preds.items()}))
    return rows


def summarize(rows):
    totals = {}
    y = np.array([np.mean(r["finishes"]) for r in rows])
    for m in rows[0]["midpoint_mm"]:
        pred = np.array([r["midpoint_mm"][m] for r in rows])
        n = sum(r["success"][g][s["choices"][m]] for r in rows for g,s in r["goals"].items())
        totals[m] = dict(completions=int(n), mae_mm=float(abs(pred-y).mean()))
    opportunities = Counter(sum(v.values()) for r in rows for v in r["success"].values())
    return dict(starts=len(rows), decisions=2*len(rows), neither=opportunities[0], sole=opportunities[1],
                both=opportunities[2], attainable=len(rows)*2-opportunities[0], methods=totals)


def paired(before, after, rows, bootstrap):
    fixes, losses, ties, by_start, delta_error, proposed, needed = [], [], [], [], [], [], []
    for r in rows:
        gain = 0
        for g,d in r["goals"].items():
            a,b = d["choices"][before], d["choices"][after]
            if a != b:
                delta = int(r["success"][g][b]) - int(r["success"][g][a])
                (fixes if delta>0 else losses if delta<0 else ties).append([r["origin"],g])
                gain += delta
        by_start.append(gain/2)
        truth = np.mean(r["finishes"])
        p,q = r["midpoint_mm"][before],r["midpoint_mm"][after]
        delta_error.append(abs(p-truth)-abs(q-truth))
        proposed.append(q-p)
        needed.append(truth-p)
    def interval(values):
        pooled = np.array(values)[bootstrap].mean(axis=1)
        return np.quantile(pooled,[.025,.975]).tolist()
    corr = float(np.corrcoef(proposed,needed)[0,1]) if np.std(proposed)>1e-8 and np.std(needed)>1e-8 else None
    return dict(fixes=fixes, losses=losses, equal_outcome_switches=ties,
                net=len(fixes)-len(losses), gain_95_pp=interval(np.array(by_start)*100),
                mae_reduction_mm=float(np.mean(delta_error)), mae_reduction_95_mm=interval(delta_error),
                improved_starts=int(np.sum(np.array(delta_error)>1e-9)),
                needed_vs_predicted_shift_correlation=corr)


def analyze(rows):
    by_stratum = {}
    rng = np.random.default_rng(291126)
    samples = []
    for label in dict.fromkeys(stratum(r["origin"]) for r in rows):
        indices = [j for j,r in enumerate(rows) if stratum(r["origin"])==label]
        by_stratum[label] = summarize([rows[j] for j in indices])
        pairs = np.array(indices).reshape(-1,2)
        assert all(group(rows[a])==group(rows[b]) for a,b in pairs)
        samples.append(pairs[rng.integers(len(pairs),size=(20000,len(pairs)))].reshape(20000,-1))
    bootstrap = np.column_stack(samples)
    contrasts = {}
    for kind in ("forecast","direct"):
        for before,after in (("contact","contact_updated"), ("start","contact_updated"),
                             ("start","start_updated"), ("contact_simple","contact_updated")):
            a,b = f"{kind}_{before}",f"{kind}_{after}"
            contrasts[f"{b} vs {a}"] = paired(a,b,rows,bootstrap)
    for a,b in (("forecast_contact_direct_mid","forecast_contact_image_mid"),
                ("forecast_contact_direct_mid","forecast_contact_updated"),("direct_contact_updated","forecast_contact_updated")):
        contrasts[f"{b} vs {a}"] = paired(a,b,rows,bootstrap)
    return dict(overall=summarize(rows),subgroups=by_stratum,comparisons=contrasts,rows=rows)


def main(robust):
    seal = study.read(HERE/"sealed.json")
    assert all(study.sha(HERE/n)==h for n,h in seal["digests"].items())
    if not robust:
        output = analyze(grade_rows(seal["rows"]))
        output["seal_sha"] = study.sha(HERE/"sealed.json")
        study.freeze(HERE/"primary-results.json",output)
        print("Primary",output["overall"],flush=True)
        return
    data = study.read(HERE/"observations.json")
    labels = label_map([r["origin"] for r in data])
    rows, folds = [], []
    for pair in sorted(set(map(group,data))):
        train = [r for r in data if group(r)!=pair]
        held = [r for r in data if group(r)==pair]
        fit = predict(train,held,{r["origin"]:labels[r["origin"]] for r in train})
        assert len(train)==46 and len(held)==2
        folds.append(dict(held_out=[r["origin"] for r in held], selected=fit["selected"],
                          training_origins=fit["training_origins"]))
        rows.extend(grade_rows(fit["rows"]))
    output = analyze(rows)
    output.update(folds=folds,primary_seal_sha=study.sha(HERE/"sealed.json"))
    study.freeze(HERE/"grouped-results.json",output)
    print("Held-pair",output["overall"],flush=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=("primary","robustness"))
    main(p.parse_args().phase=="robustness")
