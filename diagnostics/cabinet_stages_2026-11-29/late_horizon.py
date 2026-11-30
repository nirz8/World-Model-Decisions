"""Check when the observed opening difference first identifies the eventual winner."""
import sys
import numpy as np
from evaluate import HERE,read,dump
from late_evaluate import BANK,OPTIONS

def inspect(phase):
    ids=[r["seed"] for r in read(HERE/(phase+".json"))]
    rec=read(HERE/(phase+"-choices.json")) if (HERE/(phase+"-choices.json")).exists() else None
    audit=read(HERE/(phase+"-audit.json"))
    cases=[];counts={k:dict(right=0,wrong=0,tied=0) for k in (8,16,24,32,40,48,64,82)}
    for row in audit["records"]:
        seed=row["seed"];base=BANK/str(seed)
        saved=[read(base/p/"result.json") for p in OPTIONS];y=[r["first_success"] is not None for r in saved]
        if y[0]==y[1]: continue
        good=int(y[1]);rank=[]
        opens=np.array([[x["opening"] for x in r["trace"]] for r in saved])
        for k in counts:
            gap=opens[good,k]-opens[1-good,k]
            category="right" if gap>1e-7 else "wrong" if gap< -1e-7 else "tied"
            counts[k][category]+=1
        d=opens[good]-opens[1-good]
        wrong=np.flatnonzero(d<=1e-7)
        steady=int(wrong[-1]+1) if len(wrong) and wrong[-1]+1<len(d) else None
        cases.append(dict(seed=seed,fixture=row["fixture"],winner=OPTIONS[good],direct=rec[str(seed)]["direct"] if rec else None,
                          opening_difference_in_favor_of_winner32_points=float(d[32]*100),
                          opening_difference_in_favor_of_winner82_points=float(d[82]*100),
                          last_reversal_followed_by_winner_ahead=steady,
                          first_success=saved[good]["first_success"]))
    result=dict(n=len(ids),sole=len(cases),by_horizon=counts,records=cases)
    dump(HERE/(phase+"-horizon.json"),result)
    print(counts)
if __name__=="__main__":
    inspect(sys.argv[1])
