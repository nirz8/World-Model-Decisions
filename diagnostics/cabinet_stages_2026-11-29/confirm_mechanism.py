"""Separate late physical reversals from earlier prediction errors on corrected choices."""
from collections import Counter
import numpy as np
from evaluate import HERE,read,dump
from late_evaluate import BANK,OPTIONS
from right_confirm import PHASE

def summarize():
    cases=read(HERE/(PHASE+".json"));primary=read(HERE/(PHASE+"-confirmation-results.json"));rows=primary["records"]
    cmp=Counter();changes=[]
    for c,r in zip(cases,rows):
        assert r["seed"]==c["seed"];s=r["seed"];y=r["actual"];q=r["choices"]
        if q["grid32"]==q["grid64"]:continue
        u=[y[OPTIONS.index(q[k])] for k in ("grid32","grid64")];gain=u[1]-u[0]
        if sum(y)!=1:
            tag="same physical outcome";cmp[tag]+=1
            changes.append(dict(seed=s,half=r["half"],depth_mm=c["depth_mm"],gain=gain,reason=tag))
            continue
        win=int(np.argmax(y));trace=[read(BANK/str(s)/p/"result.json")["trace"] for p in OPTIONS]
        g=np.array([trace[win][j]["opening"]-trace[1-win][j]["opening"] for j in range(83)])
        if g[32]<0 and g[64]>0:tag="winning door overtook between commands 32 and 64"
        elif g[32]>0 and g[64]>0:tag="winning door already led at 32 and still led at 64"
        elif g[32]>0 and g[64]<0:tag="winning door fell behind between commands 32 and 64"
        else:tag="winner was tied or behind at one or both landmarks"
        cmp[(("fix" if gain>0 else "break")+", "+tag)]+=1
        changes.append(dict(seed=s,half=r["half"],depth_mm=c["depth_mm"],gain=gain,winner=OPTIONS[win],reason=tag,
                            winning_minus_losing_gap32_points=float(g[32]*100),winning_minus_losing_gap64_points=float(g[64]*100)))
    result=dict(switched=len(changes),categories=dict(cmp),records=changes)
    dump(HERE/(PHASE+"-mechanism.json"),result);print(result["categories"])
if __name__=="__main__":summarize()
