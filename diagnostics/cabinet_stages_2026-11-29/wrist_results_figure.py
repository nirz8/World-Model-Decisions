"""Show the independent physical forecast error and successful plan choices."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

p=Path(__file__).resolve().parent
read=lambda n:json.loads((p/(n+".json")).read_text())
r=read("late-qualification-forecast-results")
simple=read("late-qualification-progress")["completions"]
terminal=read("late-qualification-projection-results")["completions"]
labels=["Raw Cosmos · command 32","Calibrated Cosmos · command 32","Calibrated Cosmos · command 64","Direct choice"]
counts=[simple["five"],simple["corrected"],terminal["cosmos64"],simple["direct"]]
fig,(a,b)=plt.subplots(1,2,figsize=(11.5,3.7),layout="constrained",gridspec_kw={"width_ratios":[1,1.35]})
physkeys=["five","corrected","no_generated"]
vals=[r["physical"][k]["mean_gap_error_points"] for k in physkeys]
a.barh(range(3),vals,color=["#8293a3","#19766d","#46638a"],height=.55)
a.set_yticks(range(3),["Raw Cosmos","Calibrated Cosmos","Without generated images"])
a.invert_yaxis();a.set_xlim(0,2.15);a.set_xlabel("Mean error (opening percentage points)")
a.set_title("Error in the predicted action difference",loc="left",fontsize=12)
for i,v in enumerate(vals):a.text(v+.04,i,f"{v:.2f}",va="center")
b.barh(range(len(labels)),counts,color=["#8293a3","#19766d","#19766d","#46638a"],height=.55)
b.set_yticks(range(4),labels);b.invert_yaxis();b.set_xlim(0,16.5)
b.set_title("Larger-opening rule and the direct reference",loc="left",fontsize=12)
b.axvline(15,ls=":",lw=1.5,color="#333")
for i,v in enumerate(counts):b.text(v-.25,i,str(v),va="center",ha="right",color="white",fontweight="bold")
b.set_xlabel("Successful choices (16 fresh starts, 15 attainable)")
for ax in (a,b):
    ax.spines[["top","right","left"]].set_visible(False)
    ax.tick_params(axis="y",length=0)
fig.savefig(p/"independent-wrist-results.png",dpi=155)
