"""Show which starts admit an actual choice, and where forecast accuracy helps."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch, Rectangle
import numpy as np

here = Path(__file__).resolve().parent
study = json.loads((here / "results.json").read_text())
widths = sorted(study["summary"], key=int, reverse=True)
rows = study["rows"]
colors = {"neither": "#eceef0", "both": "#acd4e6", "tight": "#167570", "wide": "#d69137"}
classes = list(colors)
cells = [[classes.index(r["goals"][w]["pattern"]) for r in rows] for w in widths]
fig, ax = plt.subplots(figsize=(11, 3.6))
fig.subplots_adjust(left=.075, right=.99, bottom=.31, top=.79)
ax.imshow(cells, cmap=ListedColormap(list(colors.values())), vmin=-.5, vmax=3.5,
          aspect="auto", interpolation="nearest")
for j, w in enumerate(widths):
    comparison = study["summary"][w]["comparisons"]["side_vs_symmetric"]
    assert not comparison["breaks"]
    for i in comparison["fixes"]:
        col = next(c for c, r in enumerate(rows) if r["origin"] == i)
        ax.add_patch(Rectangle((col-.43, j-.41), .86, .82, fill=False, color="#293047", lw=2.3))
ax.set_xticks(np.arange(len(rows)), [str(r["origin"]) for r in rows], fontsize=8)
ax.set_yticks(np.arange(len(widths)), [f"{w} mm" for w in widths])
ax.set_xticks(np.arange(-.5, len(rows)), minor=True)
ax.set_yticks(np.arange(-.5, len(widths)), minor=True)
ax.grid(which="minor", color="white", linewidth=1.8)
ax.tick_params(axis="both", which="both", length=0)
for spine in ax.spines.values():
    spine.set_visible(False)
ax.set_xlabel("Saved start", labelpad=9)
fig.text(.075, .91, "Which push could actually finish?", fontsize=17, weight="bold", color="#202a34")
fig.text(.075, .837, "Each row uses the same pushes with a different distance allowed from the lane centre.",
         fontsize=10, color="#394651")
names = {"tight":"Tight only", "wide":"Wide only", "both":"Both", "neither":"Neither"}
legend = [Patch(color=colors[k], label=names[k]) for k in ("tight", "wide", "both", "neither")]
legend += [Patch(facecolor="white", edgecolor="#293047", lw=2, label="Better forecast fixed the choice")]
fig.legend(handles=legend, loc="lower center", bbox_to_anchor=(.52,.04), ncol=5,
           frameon=False, fontsize=9, columnspacing=1.8)
fig.savefig(here / "which-push-finishes.png", dpi=170, facecolor="white")
