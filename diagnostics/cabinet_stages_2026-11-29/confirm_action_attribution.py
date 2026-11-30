"""Read the native consequences of each forecast-specific disagreement in the 64-start test."""
from collections import Counter
from evaluate import HERE,dump,read
from late_evaluate import BANK,OPTIONS
from right_confirm import PHASE

def audit():
    cases=read(HERE/(PHASE+".json"));out=read(HERE/(PHASE+"-augmented-grid-choices.json"));groups={}
    for head in ("binary","peak"):
        for a,b in (("five","exchanged"),("corrected","corrected_exchanged"),("corrected","no_generated"),("five","current")):
            changed=[];counts=Counter()
            for c in cases:
                sid=str(c["seed"]);r=out[sid][head]
                if r[a]==r[b]:continue
                traces={p:read(BANK/sid/p/"result.json") for p in OPTIONS}
                success={p:z["first_success"] is not None for p,z in traces.items()}
                g=int(success[r[a]])-int(success[r[b]])
                counts[{1:"fixed",-1:"broken",0:"equal_outcome"}[g]]+=1
                changed.append(dict(seed=c["seed"],half=c["half"],depth_mm=c["depth_mm"],own=r[a],control=r[b],success=success,
                              peak_opening={p:z["peak"] for p,z in traces.items()},utility_difference=g))
            groups[head+"_"+a+"_vs_"+b]=dict(changed=len(changed),counts=dict(counts),records=changed)
    dump(HERE/(PHASE+"-action-attribution.json"),groups)
    print({k:(v["changed"],v["counts"]) for k,v in groups.items()})
if __name__=="__main__":audit()
