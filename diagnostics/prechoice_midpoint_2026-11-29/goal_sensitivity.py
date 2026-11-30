"""Integrate successful choices over lane centres, accounting for every score crossing."""
import argparse
from predict import HERE, study
import numpy as np


def score(centre, forecasts):
    """Shape is goal centre by plan, using the original average of sample minima."""
    centre = np.atleast_1d(centre)[:,None,None]
    caps = forecasts[:,:,:2].min(axis=2)
    return np.minimum(caps,5-abs(centre-forecasts[:,:,2])).mean(axis=1)


def grade(centres, a, actual, eligible):
    scores = score(centres,a)
    index = (scores[:,1]>scores[:,0]).astype(int)
    ok = eligible & (abs(centres[:,None]-actual)<5)
    return ok[np.arange(len(centres)),index], ok.any(axis=1)


def integrate(a, actual, eligible):
    caps = a[:,:,:2].min(axis=2)
    y = a[:,:,2]
    half = np.maximum(0,5-caps)
    kinks = np.r_[55.,75.,y.ravel(),(y-half).ravel(),(y+half).ravel(),actual-5,actual+5]
    edge = np.unique(np.clip(kinks,55,75))
    gap = np.diff(score(edge,a),axis=1).ravel()
    changes = gap[:-1]*gap[1:] < 0
    roots = edge[:-1][changes] - gap[:-1][changes]*np.diff(edge)[changes]/np.diff(gap)[changes]
    edge = np.unique(np.r_[edge,roots])
    centres = (edge[1:]+edge[:-1])/2
    ok, possible = grade(centres,a,actual,eligible)
    weights = np.diff(edge)/20
    exact = np.array([weights@ok,weights@possible])
    grid = 55+(np.arange(40000)+.5)/2000
    check = np.mean(grade(grid,a,actual,eligible),axis=1)
    np.testing.assert_allclose(exact,check,atol=2e-4,rtol=0)
    return exact.tolist()


def main(tail):
    rows=[]
    seal_path=HERE/("tail-sealed.json" if tail else "sealed.json")
    sealed = study.read(seal_path)
    for row in sealed["rows"]:
        i = row["origin"]
        actual,eligible=[],[]
        for plan in study.PLANS:
            trace=study.read(study.path_for(i,plan,False)/"result.json")["trace"]
            actual.append((1 if i%2 else -1)*trace[-1]["block"][1]*1000)
            eligible.append(all(t["on"] and not t["hit"] for t in trace) and trace[-1]["min_x"]>.105)
        methods={}
        for k,a in row["predictions_mm"].items():
            if tail and k not in ("forecast_contact_forecast_mean","forecast_contact_forecast_side",
                                  "forecast_contact_forecast_geometry","forecast_contact_with_images_geometry",
                                  "direct_contact_direct_geometry","forecast_contact_cosmos_offset_geometry"):
                continue
            methods[k], ceiling = integrate(np.array(a),np.array(actual),np.array(eligible))
        rows.append(dict(origin=i,attainable=ceiling,coverage=methods))
    summary = {k:float(np.mean([r["coverage"][k] for r in rows])) for k in rows[0]["coverage"]}
    result = dict(protocol_sha=study.sha(HERE/"goal_sensitivity.md"), seal_sha=study.sha(seal_path),
                  attainable=float(np.mean([r["attainable"] for r in rows])),fraction=summary,rows=rows)
    study.freeze(HERE/("tail-goal-results.json" if tail else "goal-results.json"),result)
    print(result["attainable"],summary)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--tail",action="store_true")
    main(parser.parse_args().tail)
