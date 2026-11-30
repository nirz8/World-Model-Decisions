"""Recompute the headline and both physical reversal definitions from raw traces."""
import json

import numpy as np
from scipy.spatial import ConvexHull

from package_run import HERE, OUT, PREVIOUS, ROOT, STARTS, digest


def read(path):
    return json.loads(path.read_text())


def main():
    result = read(HERE/"results.json")
    seal = read(OUT/"sealed-choices.json")
    assert result["seal_sha256"] == digest(OUT/"sealed-choices.json") == read(OUT/"rollout-receipt.json")["seal_sha256"]
    for p,h in result["source_hashes"].items():
        assert digest(ROOT/p) == h
    known = set()
    for bank in (PREVIOUS, PREVIOUS.with_name("near39_push_2026-11-25")):
        for path in (bank/"rollouts/results").glob("*-tight-0/result.json"):
            r = read(path)
            known.add((r["initial"]["physics"],tuple(r["post"])))
    assert len(known)==32
    primary = {m:0 for m in seal["rows"][0]["shifted"]["goals"]["inner"]["choices"]}
    fixes, breaks, strict, reversals = [],[],[],[]
    eligible_count = 0
    current = set()
    for i,e,reported in zip(STARTS,seal["rows"],result["rows"],strict=True):
        assert i == e["origin"] == reported["origin"]
        routes = [read(OUT/"rollouts/results"/f"{i}-{p}-0/result.json") for p in ("tight","wide")]
        phys = (routes[0]["initial"]["physics"],tuple(routes[0]["post"]))
        assert phys == (routes[1]["initial"]["physics"],tuple(routes[1]["post"]))
        assert phys not in known and phys not in current
        current.add(phys)
        sign = e["sign"]
        feasible = [not any(t["hit"] or not t["on"] for t in r["trace"]) and r["trace"][-1]["min_x"]>.105
                    for r in routes]
        for g,c in (("inner",60),("outer",70)):
            choices = e["shifted"]["goals"][g]["choices"]
            def candidates(t):
                return [p for p,r,ok in zip(("tight","wide"),routes,feasible)
                        if ok and c-5 < 1000*sign*r["trace"][t-1]["block"][1] < c+5]
            early,final = candidates(32),candidates(96)
            assert set(final) == {p for p,v in reported["goals"][g]["success"].items() if v}
            eligible_count += bool(final)
            for m,p in choices.items():
                primary[m] += int(p in final)
            d = int(choices["side_tail"] in final) - int(choices["side"] in final)
            if d:
                (fixes if d>0 else breaks).append([i,g])
            if len(early)==len(final)==1 and early!=final:
                strict.append([i,g])
            # Derive the fixed swept geometric margin from the recorded marks rather
            # than reading either hindsight choice from the fresh results.
            lateral_cap = []
            for r in routes:
                ends = np.array(r["endpoint"]["truth"])
                centre = ends.mean(axis=0)
                direction = (ends[1]-ends[0])/np.linalg.norm(ends[1]-ends[0])
                normal = np.array([-direction[1],direction[0]])
                box = np.array([centre+a*.030*direction+b*.018*normal for a in (-1,1) for b in (-1,1)])
                finish = box+[.145,0]
                verts = np.vstack((box,finish))
                hull = ConvexHull(verts)
                poly = verts[hull.vertices]
                post = np.array(e["initial"][2] if e["initial"][2] is not None else r["post"])
                ds = []
                for p,q in zip(poly,np.roll(poly,-1,axis=0)):
                    v = q-p
                    t = np.clip(np.dot(post-p,v)/np.dot(v,v),0,1)
                    ds.append(np.linalg.norm(post-(p+t*v)))
                inside = (hull.equations[:,:2]@post+hull.equations[:,2]<=0).all()
                gap = (-1 if inside else 1)*min(ds)-.012
                lateral_cap.append(1000*min(gap,finish[:,0].min()-.105))
            oracle = []
            for t in (32,96):
                scores = [min(cap,5-abs(1000*sign*r["trace"][t-1]["block"][1]-c)) for cap,r in zip(lateral_cap,routes)]
                oracle.append("wide" if scores[1]>scores[0] else "tight")
            if oracle[0] not in final and oracle[1] in final:
                reversals.append([i,g])
    s = result["summary"]["all"]
    assert s["ceilings"]["attainable"] == eligible_count
    assert all(s["completed"][m]==n for m,n in primary.items())
    assert strict == s["subgroups"]["strict_swap"]["cases"] and reversals == s["subgroups"]["oracle_reversal"]["cases"]
    main_diff = s["contrasts"]["side_tail_vs_side"]
    assert (main_diff["fixes"],main_diff["breaks"]) == (fixes,breaks)
    print(f"Verified {len(current)} fresh starts against {len(known)} archived starts, 128 route–goal grades,"
          f" {len(primary)} sealed methods, {len(reversals)} consequential reversals and {len(strict)} strict swaps.")


if __name__=="__main__":
    main()
