"""Plot the two route predictions and physical finishes on the same lane coordinates."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

HERE = Path(__file__).resolve().parent


def records(name):
    return {r["origin"]: r for r in json.loads((HERE/name).read_text())["rows"]}


sealed, actual = records("tail-sealed.json"), records("tail-grade.json")
fig, axes = plt.subplots(1, 2, figsize=(10, 4.0), sharex=True, sharey=True)
fig.subplots_adjust(left=.18, right=.98, top=.77, bottom=.28, wspace=.12)
for ax, i, title in zip(axes, (5002, 5013), ("5002 · choice recovered", "5013 · choice still missed")):
    ax.axvspan(65, 75, color="#dfefdf")
    ax.axvline(65, color="#89a489", lw=.8)
    ax.axvline(75, color="#89a489", lw=.8)
    values = [np.mean(sealed[i]["predictions_mm"]["forecast_contact_forecast_"+m],axis=0)[:,2]
              for m in ("mean","geometry")]
    for y,(tight,wide) in zip((2,1,0),[*values,actual[i]["finishes"]]):
        ax.plot([tight,wide], [y,y], color="#b6bdc0", lw=1.4, zorder=2)
        ax.scatter(tight, y, marker="o", s=68, color="#165775", zorder=3)
        ax.scatter(wide, y, marker="D", s=57, color="#b14927", zorder=3)
        for x in (tight,wide):
            ax.text(x, y+.17, f"{x:.1f}", fontsize=9, ha="center", color="#263239")
    ax.set_title(title, fontsize=12)
    ax.set(xlim=(59,79), ylim=(-.4,2.6), xticks=(60,65,70,75),
           xlabel="Sideways finish position (mm)", yticks=(0,1,2),
           yticklabels=("Recorded finish","Geometry-based drift","Average drift"))
    ax.spines[["top","right","left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
fig.suptitle("Where the two pushes finish relative to the outer lane", fontsize=15, y=.96)
fig.legend(handles=[Line2D([],[],marker="o",ls="",color="#165775",label="Tight push"),
                    Line2D([],[],marker="D",ls="",color="#b14927",label="Wide push"),
                    Patch(facecolor="#dfefdf",label="Target lane")],
           loc="lower center", ncol=3, frameon=False)
fig.savefig(HERE/"finish-positions.png", dpi=160)
