"""Compare the two readings of the same contact images against physical motion."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
rows = json.loads((HERE / "camera-results.json").read_text())["rows"]
evaluation = [row for row in rows if 5000 <= row["origin"] <= 5031]


def displacement(key):
    return np.array([
        row["frames"]["16"]["y_mm"][key] - row["frames"]["12"]["y_mm"][key]
        for row in evaluation
    ])


truth = displacement("actual")
fig, axes = plt.subplots(1, 2, figsize=(8.6, 4.5), sharex=True, sharey=True, layout="constrained")
limits = (3, 15)
for ax, key, title in zip(axes, ("camera", "known_height"), ("Fixed marker height", "Recorded marker heights")):
    measured = displacement(key)
    ax.plot(limits, limits, linestyle="--", color="#777777", linewidth=1, label="Exact agreement")
    ax.scatter(truth, measured, s=32, alpha=.75, color="#126b7e", edgecolor="white", linewidth=.45)
    ax.set(xlim=limits, ylim=limits, aspect="equal", xlabel="Actual sideways motion (mm)")
    ax.set_title(f"{title}\nMean error {np.mean(abs(measured - truth)):.2f} mm", fontsize=12)
    ax.grid(alpha=.16)
axes[0].set_ylabel("Sideways motion from images (mm)")
axes[0].legend(loc="upper left", fontsize=9, frameon=False)
fig.suptitle("Reading the same 32 contacts, steps 12–16", fontsize=15)
fig.savefig(HERE / "sideways-estimates.png", dpi=160)
