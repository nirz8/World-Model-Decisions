"""Plot the measured door motion and the observed loss of grip or onset of collision."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here=Path(__file__).resolve().parent
base=here.parents[1]/"outputs/cabinet_latebank_2026-11-29/results"
fig,axes=plt.subplots(1,2,figsize=(9,4.1),layout="constrained",sharex=True,sharey=True)
for ax,seed,title in zip(axes,(6302,6313),("6302 · The straight wrist hits the fridge","6313 · The turned wrist loses the handle")):
    for option,color,label in (("continue","#225781","Continue straight"),("steer","#a74f20","Turn away")):
        trace=json.loads((base/str(seed)/option/"result.json").read_text())["trace"]
        ax.plot([r["t"] for r in trace],[100*r["opening"] for r in trace],lw=2.3,color=color,label=label)
        if seed==6302 and option=="continue":
            e=next(r for r in trace if r["fridge"])
            ax.scatter(e["t"],100*e["opening"],marker="x",s=60,c="black",zorder=3)
        if seed==6313 and option=="steer":
            last=max(r["t"] for r in trace if r["contacts"])
            if last+1<len(trace):
                ax.scatter(last+1,100*trace[last+1]["opening"],marker="x",s=60,c="black",zorder=3)
    ax.axhline(90,color="0.4",ls="--",lw=1);ax.axvline(32,color="0.58",ls=":",lw=1.25)
    ax.set(title=title,xlabel="Commands after the wrist choice",xlim=(0,82),ylim=(60,108))
    ax.grid(axis="y",alpha=.13)
axes[0].set_ylabel("Door opening (%)")
axes[0].legend(frameon=False,loc="lower right")
axes[1].text(80,91,"Success",ha="right",fontsize=9,color="0.35")
axes[1].text(33,62,"Forecast horizon",fontsize=8,color="0.35")
fig.savefig(here/"wrist-opposite-winners.png",dpi=155)
