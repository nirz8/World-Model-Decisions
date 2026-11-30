"""Independently regrade actual trajectories and verify identical pre-choice evidence."""
from collections import Counter
import numpy as np
from evidence import DEV,TEST,OUT,OLD,HERE,PLANS,probe_dir,previous,read,sha


def main():
    sealed=read(OUT/"sealed.json")
    result=read(HERE/"results.json")
    assert result["seal_sha256"]==read(OUT/"receipt.json")["seal_sha256"]==sha(OUT/"sealed.json")
    touch=[]
    totals={k:Counter() for k in ("live","exact")}
    possible=dict(live=0,exact=0)
    for i in DEV+TEST:
        d=probe_dir(i)
        prefix=read(d/"prefix.json")
        contact=next((v["t"] for v in prefix["trace"] if v["push"]),None)
        touch.append(contact)
        assert [v["t"] for v in prefix["trace"]]==list(range(1,17))
        with np.load(d/"legal16.npz") as native,np.load(d/"obs16.npz") as direct:
            assert len(native.files)==6
            for n in native.files:
                np.testing.assert_array_equal(native[n],direct[n])
        if i not in TEST:
            continue
        row=sealed["test"][str(i)]
        assert len(row["contact"])==4
        live=OUT/f"trial{(1,4)[i%2]}/results"/f"{i}-tight-0"
        for t in (0,12,14,16):
            with np.load(d/f"obs{t}.npz") as a,np.load(live/f"obs{t}.npz") as b:
                assert all(np.array_equal(a[n],b[n]) for n in a.files)
        for cohort in ("live","exact"):
            actual={}
            for p in PLANS:
                source=previous(i)/"rollouts/results"/f"{i}-{p}-0" if p=="wide" or cohort=="exact" else live
                rec=read(source/"result.json")
                valid=all(step["on"] and not step["hit"] for step in rec["trace"]) and rec["trace"][-1]["min_x"]>.105
                dist=rec["trace"][-1]["block"][1]*1000*(1 if i%2 else -1)
                actual[p]=[valid and lo<dist<lo+10 for lo in (55,65)]
            for j,g in enumerate(("inner","outer")):
                success={p:v[j] for p,v in actual.items()}
                want=result[cohort]["rows"][i-5000]["goals"][g]
                assert success==want["success"]
                possible[cohort]+=int(any(success.values()))
                for m,scores in row[cohort][g]["scores_mm"].items():
                    plan=PLANS[int(np.argmax(scores))]
                    assert plan==row[cohort][g]["choices"][m]==want["choices"][m]
                    totals[cohort][m]+=int(success[plan])
                totals[cohort]["goal_rule"]+=int(success[PLANS[j]])
    for cohort in totals:
        assert dict(totals[cohort])==result[cohort]["completed"]
        assert possible[cohort]==result[cohort]["attainable"]
    print("Verified all 48 shared contact inputs, actual contact from step",min(touch),"to",max(touch),
          ", 32 branch histories and 256 live/reset route–goal grades.")
    print("Verified choices from sealed margins and all method totals.")


if __name__=="__main__":
    main()
