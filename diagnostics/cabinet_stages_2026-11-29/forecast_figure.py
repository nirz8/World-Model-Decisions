"""Compare the action effect in generated and recorded futures on the same physical axis."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root=Path(__file__).resolve().parent
def load(name):
    return json.loads((root/(name+".json")).read_text())

original=load("qualification-results")["records"]
forecasts=load("qualification-forecast-choices")
truth=[];camera=[];raw=[]
for row in original:
    truth.append(np.subtract(*np.asarray(row["truth"])[:,0])*100)
    camera.append(np.subtract(*np.asarray(row["measured"])[:,0])*100)
    pred=np.mean(forecasts[str(row["seed"])]["5"]["opening_and_grip"],axis=0)
    raw.append(np.subtract(*pred[:,0])*100)
fig,axes=plt.subplots(1,2,figsize=(8.8,4.7),layout="constrained",sharex=True,sharey=True)
for ax,y,title,col in zip(axes,(raw,camera),("Cosmos five-step forecast","Recorded camera views"),("#a84b25","#14736e")):
    ax.plot([-2,14],[-2,14],color="#777",ls="--",lw=1,label="Perfect reading")
    ax.axhline(0,color="#aaaaaa",lw=.8)
    ax.scatter(truth,y,c=col,s=38,alpha=.85,edgecolors="white",linewidths=.65)
    ax.set(xlabel="Actual opening difference (points)",title=title)
    ax.grid(alpha=.14)
    ax.set_aspect("equal",adjustable="box")
axes[0].set_ylabel("Opening difference read from pictures (points)")
axes[1].legend(frameon=False,loc="upper left")
fig.suptitle("Which grip opens the door farther after 32 commands?",fontsize=14)
fig.savefig(root/"grip-action-effect.png",dpi=148)
