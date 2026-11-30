"""Plot the measured block centre for the outer target at start 4915."""
import json
from pathlib import Path

import matplotlib.pyplot as plt

here = Path(__file__).resolve().parent
data = json.loads((here / "centre-check.json").read_text())
case = next(r for r in data["rows"] if r["origin"] == 4915)
sealed = json.loads((here / "choices.json").read_text())
sign = next(r["sign"] for r in sealed["rows"] if r["origin"] == 4915)
source = here.parents[1] / "outputs/side_contact_push_2026-11-25/rollouts/results"
fig, ax = plt.subplots(figsize=(8.3, 3.9))
fig.subplots_adjust(left=.11, right=.97, top=.81, bottom=.17)
fig.text(.11, .925, "The winning push changed after step 32", fontsize=17, weight="bold", color="#233246")
fig.text(.11, .862, "Start 4915  ·  Outer finish target  ·  Recorded simulator position", fontsize=10, color="#3a4c60")
ax.axhspan(65, 75, color="#dcece6")
for h in (65,75):
    ax.axhline(h, color="#7f9e8f", linewidth=.95)
ax.text(54, 69.0, "target band", color="#466b5c", fontsize=9)
for j, (plan, color) in enumerate((("tight","#286590"),("wide","#a65328"))):
    trace = json.loads((source / f"4915-{plan}-0/result.json").read_text())["trace"][31:]
    xs = [r["t"] for r in trace]
    ys = [1000*sign*r["block"][1] for r in trace]
    assert abs(ys[0]-case["proxy32_center32_center96_mm"][j][1]) < 1e-9
    assert abs(ys[-1]-case["proxy32_center32_center96_mm"][j][2]) < 1e-9
    ax.plot(xs,ys,color=color,lw=2.2)
    ax.scatter([32,96],[ys[0],ys[-1]],color=color,s=25,zorder=3)
    ax.annotate(f"{plan.capitalize()}  {ys[0]:.1f}",(32,ys[0]),(5,-13),textcoords="offset points",
                color=color,fontsize=9,weight="bold")
    ax.annotate(f"{ys[-1]:.1f}  {plan}",(96,ys[-1]),(-4,6),textcoords="offset points",
                ha="right",color=color,fontsize=9,weight="bold")
ax.set_xlim(31,97)
ax.set_ylim(61.8,78.9)
ax.set_xticks([32,48,64,80,96])
ax.set_yticks([63,65,70,75,78])
ax.set_xlabel("Command step")
ax.set_ylabel("Sideways position (mm)")
ax.spines[["right","top"]].set_visible(False)
fig.savefig(here/"after-step-32.png",dpi=170)
