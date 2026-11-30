"""Grade native hinge traces and audit identical starts, plans, continuations and full replays."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/"outputs"/HERE.name/"results/cabinets"


def read(d):
    return json.loads((d/"result.json").read_text())


def summarize(r,side):
    trace=r["trace"]
    assert [t["t"] for t in trace]==list(range(-127,161))
    opened=np.array([(-1 if side=="left" else 1)*t["hinge"]/(np.pi/2) for t in trace])
    np.testing.assert_allclose(opened,[t["opening"] for t in trace],atol=1e-9,rtol=0)
    assert (opened>=.9).tolist()==[t["success"] for t in trace]
    assert not any(t["success"] for t in trace[:128])
    after=trace[128:]
    contact=[t["t"] for t in after if t["contacts"]]
    first=next((t["t"] for t in after if t["success"]),None)
    assert r["first_success"]==first and r["success"]==(first is not None)
    assert r["max_open"]==max(t["opening"] for t in after)
    return dict(success=r["success"],first_success=first,max_open=r["max_open"],
                open_at_decision=trace[127]["opening"],open_at_32=after[31]["opening"],
                open_at_end=trace[-1]["opening"],contact_at_decision=trace[127]["contacts"],
                decision_pad_distance_mm=trace[127]["hand_to_target_mm"],
                closest_approach_mm=min(t["hand_to_target_mm"] for t in trace[:128]),
                contact_steps=len(contact),first_contact=min(contact,default=None),last_contact=max(contact,default=None))


def main():
    cases=[]
    pixel_counts=[]
    def compare_image(a,b):
        diff=abs(np.array(Image.open(a),int)-np.array(Image.open(b),int))
        pixel_counts.append([int(np.count_nonzero(diff)),int(diff.max()),float(diff.mean())])
        assert diff.mean() < .01,(a,b,diff.mean())
    for i in range(6100,6104):
        d=SOURCE/str(i)
        meta=json.loads((d/"reset/reset.json").read_text())
        assert meta["fixture_type"]=="SingleCabinet" and meta["instruction"]=="open the cabinet door"
        paths=[d/"keep-0",d/"reseat-0"]
        pair=[read(p) for p in paths]
        assert pair[0]["trace"][:128]==pair[1]["trace"][:128]
        assert pair[0]["prefix_and_plans_sha"]==pair[1]["prefix_and_plans_sha"]
        with np.load(paths[0]/"plans.npz") as a,np.load(paths[1]/"plans.npz") as b:
            for k in a.files:np.testing.assert_array_equal(a[k],b[k])
            np.testing.assert_array_equal(a["keep"][32:],a["reseat"][32:])
            assert not np.array_equal(a["keep"][:32],a["reseat"][:32])
        for pos in (54,105,128):
            for p in (paths[0]/f"prefix{pos}").glob("*.png"):
                compare_image(p,paths[1]/f"prefix{pos}"/p.name)
        result={route:summarize(r,"right" if i%2 else "left") for route,r in zip(("keep","reseat"),pair)}
        cases.append(dict(seed=i,fixture=meta["fixture"],**result))
        if i==6100:
            for p,r in zip(paths,pair):
                repeat=read(d/f"{r['route']}-1")
                for k in ("success","first_success","trace","prefix_and_plans_sha"):
                    assert r[k]==repeat[k],k
                for step in ("step16","step32","step96","step160"):
                    for file in (p/step).glob("*.png"):
                        compare_image(file,d/f"{r['route']}-1"/step/file.name)
    counts={p:sum(r[p]["success"] for r in cases) for p in ("keep","reseat")}
    result=dict(cases=cases,counts=counts,attainable=sum(any(r[p]["success"] for p in counts) for r in cases),
                both_demonstrated=all(counts.values()),exact_physical_replays=2,
                matched_views=len(pixel_counts),identical_views=sum(n==0 for n,v,mae in pixel_counts),
                max_changed_channels=max(n for n,v,mae in pixel_counts),
                max_channel_difference=max(v for n,v,mae in pixel_counts),worst_view_mae=max(z for n,v,z in pixel_counts))
    (HERE/"commission-results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result["counts"]),result["attainable"])


if __name__=="__main__":
    main()
