"""Count the three links from smaller forecast error to a successful physical switch."""
import sys
import numpy as np
from evaluate import HERE,read,dump
from late_evaluate import OPTIONS,BANK,truth

def summarize(phase):
    cases=read(HERE/(phase+".json"));f=read(HERE/(phase+"-forecast-choices.json"));proj=read(HERE/(phase+"-projection-choices.json"))
    records=[]
    for c in cases:
        s=c["seed"];k=str(s);lab,measured,_=truth(s);raw=np.array(f[k]["five"]["properties"]);cal=np.array(f[k]["corrected"]["properties"])
        gap=lambda x:x[0,0]-x[1,0]
        t32=gap(measured);a=f[k]["five"]["progress_choice"];b=f[k]["corrected"]["progress_choice"];later=proj[k]["cosmos64"]["choice"]
        y=lambda name:int(lab[OPTIONS.index(name)])
        t64=np.subtract(*[read(BANK/k/p/"result.json")["trace"][64]["opening"] for p in OPTIONS])
        winner=OPTIONS[lab.argmax()] if sum(lab)==1 else None
        winnersign=(1 if winner=="continue" else -1) if winner else 0
        records.append(dict(seed=s,sole=winner is not None,winner=winner,native=lab.astype(int).tolist(),
                            raw_gap=float(gap(raw)),corrected_gap=float(gap(cal)),actual_gap32=float(t32),actual_gap64=float(t64),
                            lower_error=abs(gap(cal)-t32)<abs(gap(raw)-t32),switched=b!=a,utility_gain=y(b)-y(a),
                            switch_later=b!=later,later_gain=y(later)-y(b),early_ranks_winner=bool(winnersign*t32>0),
                            late_ranks_winner=bool(winnersign*t64>0)))
    def count(test):return sum(bool(test(v)) for v in records)
    result=dict(n=len(records),sole=count(lambda v:v["sole"]),improved_gap=count(lambda v:v["lower_error"]),
                improved_without_switch=count(lambda v:v["lower_error"] and not v["switched"]),
                switches=count(lambda v:v["switched"]),switches_without_utility=count(lambda v:v["switched"] and v["utility_gain"]==0),
                switches_fixing=count(lambda v:v["utility_gain"]>0),switches_breaking=count(lambda v:v["utility_gain"]<0),
                actual32_ranks_eventual_winner=count(lambda v:v["sole"] and v["early_ranks_winner"]),
                actual64_ranks_eventual_winner=count(lambda v:v["sole"] and v["late_ranks_winner"]),
                longer_forecast_fixes=count(lambda v:v["later_gain"]>0),longer_forecast_breaks=count(lambda v:v["later_gain"]<0))
    for v in records:v["lower_error"]=bool(v["lower_error"])
    dump(HERE/(phase+"-transfer.json"),dict(counts=result,records=records));print(result)
if __name__=="__main__":summarize(sys.argv[1])
