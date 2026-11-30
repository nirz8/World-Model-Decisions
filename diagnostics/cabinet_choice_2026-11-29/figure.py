"""Plot the measured cabinet opening for both branches from each common grip."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
DATA=HERE.parents[1]/"outputs"/HERE.name/"results/cabinets"
fig,axes=plt.subplots(2,2,figsize=(9,5.7),sharex=True,sharey=True,layout="constrained")
for i,ax in zip(range(6100,6104),axes.flat):
    for route,name,color,dash in (("keep","Keep grip","#17687e","-"),("reseat","Re-seat grip","#b65429","--")):
        trace=json.loads((DATA/str(i)/f"{route}-0/result.json").read_text())["trace"]
        rows=[r for r in trace if r["t"]>=0]
        ax.plot([r["t"] for r in rows],[100*r["opening"] for r in rows],dash,color=color,label=name)
    ax.axhline(90,color="#586344",linestyle=":",label="Native success (90%)")
    ax.axvline(32,color="#999999",lw=.9)
    ax.set_title(f"{i} · {'right' if i%2 else 'left'} hinge")
    ax.set_xlim(0,160);ax.set_ylim(-2,max(103,ax.get_ylim()[1]))
    ax.spines[["right","top"]].set_visible(False)
    if i>=6102: ax.set_xlabel("Commands after choosing")
    if i%2==0: ax.set_ylabel("Door opening (%)")
axes[0,0].legend(loc="lower right",fontsize=8,frameon=False)
fig.suptitle("Cabinet opening on matched simulated starts")
fig.savefig(HERE/"commission-opening.png",dpi=150)
