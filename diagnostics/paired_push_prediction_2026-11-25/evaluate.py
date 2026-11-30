"""Compare pre-action choices with both observed outcomes and audit physical pairing."""
from collections import Counter
from itertools import product
import hashlib

import numpy as np

from forecast import ALL, HERE, METHODS, OUT, PLANS, ROOT, SEEDS, TEST, best, freeze, read, score, sha


def array_hash(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def paired_interval(values):
    # Exact distribution of the prespecified paired bootstrap: select two origins
    # with replacement within each of the eight strata, keeping plans together.
    assert len(values) == 16
    counts = Counter({0:1})
    for k in range(8):
        cell = [values[k], values[k+8]]
        new = Counter()
        for current, weight in counts.items():
            for a, b in product(cell, repeat=2):
                new[current+a+b] += weight
        counts = new
    def quantile(q):
        cumulative = 0
        for total, n in sorted(counts.items()):
            cumulative += n
            if cumulative >= q*sum(counts.values()):
                return total/len(values)
    return [quantile(.025),quantile(.975)]


def matched(rows, method, reference):
    deltas = [int(r["completed"][method])-int(r["completed"][reference]) for r in rows]
    return dict(fixes=deltas.count(1), breaks=deltas.count(-1), net=sum(deltas),
                switches=sum(r["choices"][method]!=r["choices"][reference] for r in rows),
                gain_fraction=sum(deltas)/len(deltas), paired_interval=paired_interval(deltas))


def audit_forecasts():
    assert read(OUT/"forecast-status.json") == [0,0]
    for gpu in (2,3):
        expected = [dict(seed=s,steps=5,frames=(5 if s==195 else 6))
                    for _ in range(8) for s in (195,*SEEDS,*SEEDS)]
        assert read(OUT/f"predict{gpu}/calls.json") == expected


def verify_route(origin, plan, staged, entry):
    d = OUT/"rollouts/results"/f"{origin}-{plan}-0"
    commands = np.load(d/"commands.npy")
    np.testing.assert_array_equal(np.load(staged/f"{plan}.npy"), commands[:32])
    assert commands.shape==(96,7) and np.isfinite(commands).all()
    r = read(d/"result.json")
    assert (r["seed"], r["side"], r["repeat"]) == (origin, plan, 0)
    assert sha(d/"calibration.json")==entry["inputs"]["calibration.json"]
    with np.load(staged/"obs0.npz") as a, np.load(d/"obs0.npz") as b:
        assert set(a.files)==set(b.files)
        for k in a.files:
            np.testing.assert_array_equal(a[k],b[k])
            if k in r["initial"]["observation_hashes"]:
                assert array_hash(a[k])==r["initial"]["observation_hashes"][k]
    assert array_hash(commands)==r["command_sha"] and array_hash(commands[32:])==r["tail_sha"]
    assert r["initial"]["physics"]==read(staged/"setup.json")["initial"]["physics"]
    trace = r["trace"]
    assert [t["t"] for t in trace]==list(range(1,97)) and all(t["substeps"]==25 for t in trace)
    final = trace[-1]
    passed = (all(t["on"] and not t["hit"] for t in trace) and
              final["min_x"]>.105 and abs(final["block"][1])<.075)
    assert passed==r["success"]
    return r, commands


def accuracy(samples, truth, method):
    # Per-start errors average over matched seeds (seeds are not independent decisions).
    estimates = np.array([s["poses"][method] for s in samples])
    delta_error = np.diff(estimates, axis=1)[:,0] - (truth[1]-truth[0])
    return dict(absolute_mm=float(1000*np.linalg.norm(estimates-truth, axis=-1).mean()),
                difference_mm=float(1000*np.sqrt((delta_error**2).sum(axis=-1).mean(axis=1)).mean()),
                mean_difference_mm=float(1000*np.sqrt((delta_error.mean(axis=0)**2).sum(axis=-1).mean())))


def main():
    seal = OUT/"sealed-choices.json"
    receipt = read(OUT/"rollout-receipt.json")
    assert receipt["seal_sha256"]==sha(seal)
    bank = read(seal)
    for name,digest in bank["frozen"].items():
        assert sha(ROOT/name)==digest
    audit_forecasts()
    assert read(OUT/"rollouts/results/finished.json")==[[i,p,0] for i in TEST for p in PLANS]
    rows=[]
    for i,entry in zip(TEST,bank["rows"],strict=True):
        assert entry["origin"]==i
        staged = OUT/"stage/results"/f"{i}-start-0"
        for name,digest in entry["inputs"].items():
            assert sha(staged/name)==digest
        outcomes, commands = zip(*(verify_route(i,p,staged,entry) for p in PLANS))
        np.testing.assert_array_equal(commands[0][32:],commands[1][32:])
        assert not np.array_equal(commands[0][:32],commands[1][:32])
        truth = np.array([r["endpoint"]["truth"] for r in outcomes])
        success = {p:r["success"] for p,r in zip(PLANS,outcomes)}
        post = entry["initial"][2]
        choices = dict(entry["choices"])
        if post is None:
            choices["true_pose"]="tight"
        else:
            choices["true_pose"]=best({p:score(m,post) for p,m in zip(PLANS,truth)})
        np.testing.assert_array_equal(outcomes[0]["post"],outcomes[1]["post"])
        true_post=outcomes[0]["post"]
        choices["true_scene"]=best({p:score(m,true_post) for p,m in zip(PLANS,truth)})
        finished={k:success[p] for k,p in choices.items()}
        samples=entry["samples"]
        for s in samples:
            for p,digest in zip(PLANS,s["image_hashes"]):
                assert sha(OUT/f"predict{2+i%2}"/f"{i}-{p}-{s['seed']}.npz")==digest
        rows.append(dict(origin=i, success=success, choices=choices, completed=finished, scores=entry["scores"],
                         true_scores=None if post is None else [score(m,post) for m in truth],
                         first_hit=[r["first_hit"] for r in outcomes],
                         final_y_mm=[r["trace"][-1]["block"][1]*1000 for r in outcomes],
                         final_back_x_mm=[r["trace"][-1]["min_x"]*1000 for r in outcomes],
                         read=sum(sum(s["readable"]) for s in samples),
                         errors={m:accuracy(samples,truth,m) for m in METHODS} if samples else {}))
    methods=[*ALL,"true_pose","true_scene"]
    totals={k:sum(r["completed"][k] for r in rows) for k in methods}
    patterns=Counter("both" if all(r["success"].values()) else next((p for p,v in r["success"].items() if v),"neither") for r in rows)
    errors={m:{key:float(np.mean([r["errors"][m][key] for r in rows if r["errors"]]))
               for key in ("absolute_mm","difference_mm","mean_difference_mm")} for m in METHODS}
    primary={k:matched(rows,"both",k) for k in methods if k!="both"}
    summary=dict(starts=len(rows), both_actions=32, generated=sum(r["read"] for r in rows),
                 starts_with_pose_errors=sum(bool(r["errors"]) for r in rows),
                 ceiling=sum(any(r["success"].values()) for r in rows), patterns=dict(patterns),
                 completions=totals, mean_errors=errors, comparisons=primary)
    freeze(HERE/"results.json",dict(seal_sha256=sha(seal),summary=summary,rows=rows))
    print(summary)

if __name__=="__main__":
    main()
