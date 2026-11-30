"""Use the same transparent opening-only score at each forecast and measurement quality."""
import sys
import numpy as np
from evaluate import HERE,dump,read
from forecast_scores import paired
from late_evaluate import OPTIONS,truth

phase=sys.argv[1]
forecasts=read(HERE/(phase+"-forecast-choices.json"))
graded=read(HERE/(phase+"-results.json"))
rows=graded["rows"];y=np.array([r["outcomes"] for r in rows])
rules={};n=len(rows);idx=np.arange(n)
for m in ("one","five","corrected","no_generated","exchanged","corrected_exchanged"):
    rules[m]=np.array([OPTIONS.index(forecasts[str(r["seed"])][m]["progress_choice"]) for r in rows])
direct=np.array([OPTIONS.index(r["direct"]) for r in rows]);rules["direct"]=direct
gaps={}
for name,field in (("recorded","measured"),("true_hinge","truth")):
    props=np.array([r[field] for r in rows]);g=props[:,0,0]-props[:,1,0];gaps[name]=g
    rules[name]=np.where(g==0,direct,(g<0).astype(int))
u={m:y[idx,v] for m,v in rules.items()}
out=dict(n=n,completions={m:int(a.sum()) for m,a in u.items()},
         comparisons={m+"_vs_"+q:paired(u[m],u[q]) for m,q in (("five","one"),("corrected","five"),
            ("corrected","no_generated"),("corrected","direct"),("recorded","direct"),("true_hinge","direct"))},
         rows=[dict(seed=r["seed"],actual_gap=float(gaps["true_hinge"][i]),estimated_gap=float(gaps["recorded"][i]),
                    direct=r["direct"],outcomes=r["outcomes"],choices={m:OPTIONS[v[i]] for m,v in rules.items()}) for i,r in enumerate(rows)])
dump(HERE/(phase+"-progress.json"),out)
print(out["completions"])
