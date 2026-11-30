"""Post-grade diagnostic separating planar landmark offset from subsequent physical motion."""
import numpy as np

from study import BASES, OUT, SEALED, TEST, early_geometry, margins
from development import (DEV, HERE, OLD, PLANS, SELECTED, TARGET_NAMES, array_choice, features,
                         freeze, read, ridge, sha)


def observed(directory, e):
    positions = []
    for p in PLANS:
        r = read(directory/"rollouts/results"/f"{e['origin']}-{p}-0/result.json")
        scale = 1000*e["sign"]
        proxy = np.mean(np.array(r["endpoint"]["truth"])[:,1])
        center32 = r["trace"][31]["block"][1]
        center96 = r["trace"][95]["block"][1]
        positions.append(scale*np.array([proxy,center32,center96]))
    return np.array(positions)


def main():
    dev = read(OLD/"sealed-choices.json")["rows"]
    assert tuple(e["origin"] for e in dev) == DEV
    x = [features(e,True) for e in dev]
    targets = np.diff([observed(OLD,e) for e in dev], axis=2)
    weights = np.asarray(ridge(x,targets)).reshape(len(x[0]),2,2)
    design = read(SELECTED)
    np.testing.assert_allclose(weights.sum(axis=2), design["weights"]["drift"], atol=1e-12, rtol=0)
    evaluation = read(OUT/"sealed-choices.json")["rows"]
    results = read(HERE/"results.json")
    sealed = read(SEALED)
    assert results["seal_sha256"] == sha(SEALED)
    rows, totals = [], {}
    correct = {g:0 for g in TARGET_NAMES}
    centres, width = design["selected"]["centres"], design["selected"]["half_width"]
    for i,e,r,s in zip(TEST,evaluation,results["rows"],sealed["rows"],strict=True):
        assert i == e["origin"] == r["origin"] == s["origin"]
        positions = observed(OUT,e)
        terms = np.einsum("f,frt->rt",features(e,True),weights)
        measured = np.diff(positions, axis=1)
        np.testing.assert_allclose(terms.sum(axis=1),s["drift_mm"],rtol=0,atol=1e-10)
        early = np.array(r["early_geometry_mm"])
        np.testing.assert_allclose(positions[:,[0,2]],np.column_stack((early[:,1],np.array(r["actual_components_mm"])[:,2])))
        choices, completed = {}, {}
        for g,c in zip(TARGET_NAMES,centres,strict=True):
            ground = r["goals"][g]["success"]
            for p,y in zip(PLANS,positions[:,2],strict=True):
                raw = read(OUT/"rollouts/results"/f"{i}-{p}-0/result.json")
                passed = (raw["first_hit"] is None and all(t["on"] for t in raw["trace"])
                          and raw["trace"][-1]["min_x"]>.105 and c-width<y<c+width)
                assert passed==ground[p]
            correct[g] += int(any(ground.values()))
            chosen = {}
            for name,shift in [("early_mark",0), ("physical_center32",measured[:,0]),
                               ("early_mark_plus_true_motion",measured[:,1]), ("physical_center96",measured.sum(axis=1))]:
                chosen[name] = array_choice(margins(early,c,width,shift))
            assert chosen["early_mark"] == r["goals"][g]["choices"]["true_early"]
            assert chosen["physical_center96"] == r["goals"][g]["choices"]["true_final_y"]
            for m in BASES:
                geometry = np.array([[early_geometry(p,e["initial"][2],e["sign"]) for p in sample["poses"][m]]
                                     for sample in e["samples"]])
                for name,shift in [("early",0),("offset",terms[:,0]),("motion",terms[:,1]),("both",terms.sum(axis=1))]:
                    chosen[m+"_"+name] = array_choice(margins(geometry,c,width,shift).mean(axis=0))
                assert chosen[m+"_early"] == s["goals"][g]["choices"][m]
                assert chosen[m+"_both"] == s["goals"][g]["choices"][m+"_tail"]
            choices[g] = chosen
            completed[g] = {m:ground[p] for m,p in chosen.items()}
            for m,ok in completed[g].items():
                totals[m] = totals.get(m,0) + int(ok)
        rows.append(dict(origin=i, proxy32_center32_center96_mm=positions.tolist(),
                         fitted_offset_and_motion_mm=terms.tolist(), choices=choices, completed=completed))
    assert sum(correct.values()) == results["summary"]["ceilings"]["attainable"]
    abs_terms = np.abs(np.diff([r["proxy32_center32_center96_mm"] for r in rows],axis=2))
    frozen = dict(original_sha256=sha(HERE/"results.json"), weights=weights.tolist(),
                  mean_absolute_offset_and_motion_mm=abs_terms.mean(axis=(0,1)).tolist(),
                  totals=totals, rows=rows)
    freeze(HERE/"centre-check.json",frozen)
    print(totals, frozen["mean_absolute_offset_and_motion_mm"])


if __name__ == "__main__":
    main()
