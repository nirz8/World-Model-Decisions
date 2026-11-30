"""Plot native opening and the observed grip used for the second test."""
from pathlib import Path
import json

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "outputs"
NEW = ROOT / HERE.name / "results"
OLD = ROOT / "cabinet_choice_2026-11-29/results/cabinets"


def trace(path):
    return [r for r in json.loads(path.read_text())["trace"] if r["t"] >= 0]


def curve(ax, rows, label, color, style="-"):
    ax.plot([r["t"] for r in rows], [100*r["opening"] for r in rows],
            color=color, ls=style, lw=2, label=label)


def main():
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(12.2, 3.7),
                                  gridspec_kw={"width_ratios": [1.25, .9, 1.25]},
                                  layout="constrained")
    for route, color in [("keep", "#176779"), ("reseat", "#ac550e")]:
        label = "Keep" if route == "keep" else "Re-seat"
        curve(a, trace(OLD / "6102" / (route+"-0") / "result.json"), label + ", original", color, "--")
        curve(a, trace(NEW / ("6102-"+route) / "result.json"), label + ", extended", color)
    a.axvline(144, ls=":", color="#555")
    a.set(xlim=(130, 161), ylim=(68, 104), title="6102 · End of the pull")
    pic = NEW / "6101-wrist_staged/decision/robot0_eye_in_hand.png"
    b.imshow(np.asarray(Image.open(pic)))
    b.annotate("Handle", xy=(151, 122), xytext=(110, 37), color="white",
               arrowprops=dict(arrowstyle="->", color="white"))
    b.annotate("Fingers", xy=(116, 177), xytext=(55, 214), color="#111",
               arrowprops=dict(arrowstyle="->", color="#111"))
    b.set_title("6101 · Before the choice")
    b.axis("off")
    closure = ROOT / "cabinet_closure_2026-11-29/results"
    for route, timing, label, color, style in [
        ("wrist", "before_pull", "Wrist-guided, wait before pull", "#176779", "-"),
        ("wrist", "after_pull", "Wrist-guided, wait after pull", "#626262", "--"),
        ("fixed", "before_pull", "Fixed offset, wait before pull", "#ac550e", ":")]:
        path = closure / ("6101-"+route+"_staged-"+timing) / "result.json"
        curve(c, trace(path), label, color, style)
    c.annotate("Arm touches fridge", xy=(119, 77.54), xytext=(38, 86), fontsize=8,
               arrowprops=dict(arrowstyle="->", color="#444"))
    c.set(xlim=(0, 173), ylim=(-4, 107), title="6101 · Grip timing test")
    for ax in (a, c):
        ax.axhline(90, c="#7d3456", linewidth=1, ls=":")
        ax.set(xlabel="Command after the choice", ylabel="Door opening (%)")
        ax.grid(axis="y", alpha=.16)
        if ax is c:
            ax.legend(loc="lower right", bbox_to_anchor=(1., .07), framealpha=.95, fontsize=8)
        else:
            ax.legend(frameon=False, fontsize=8)
    fig.savefig(HERE / "cabinet-tests.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    main()
