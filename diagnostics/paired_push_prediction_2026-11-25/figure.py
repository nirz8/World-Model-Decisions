"""Show physical forecast error and actual chosen outcomes at every fresh start."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
import numpy as np

base=Path(__file__).resolve().parent


def main():
    rows=json.loads((base/"results.json").read_text())["rows"]
    fig, (left,right)=plt.subplots(1,2,figsize=(11.5,6.8),sharey=True,
                                   gridspec_kw={"width_ratios":[1,1.5]})
    y=np.arange(len(rows))
    a=[r["errors"].get("raw",{}).get("absolute_mm",np.nan) for r in rows]
    b=[r["errors"].get("both",{}).get("absolute_mm",np.nan) for r in rows]
    left.hlines(y,np.minimum(a,b),np.maximum(a,b),color="#c5ccd4",lw=1.5)
    left.scatter(a,y,label="Raw Cosmos",s=23,color="#666780",zorder=3)
    left.scatter(b,y,label="Corrected Cosmos",s=23,color="#007893",zorder=3)
    left.set_xlabel("Mean landmark error at step 32 (mm)")
    left.set_title("How far off was the forecast?",loc="left",weight="bold",fontsize=12,pad=13)
    left.set_yticks(y,[str(r["origin"]) for r in rows])
    left.set_ylim(len(rows)-.5,-.5)
    left.legend(loc="upper left",bbox_to_anchor=(0,-.12),frameon=False,ncol=2,fontsize=9)
    left.grid(axis="x",alpha=.2)
    colors={True:"#16765b",False:"#ad442f","both":"#d8ebe4","neither":"#eddad3"}
    keys=["raw","both","command_fit","direct","true_pose"]
    labels=["Raw\nCosmos","Corrected\nCosmos","Fitted\ncommand","Direct\nchoice","True early\npose"]
    for yi,r in enumerate(rows):
        succ=r["success"]
        same=succ["wide"]==succ["tight"]
        for xi,key in enumerate(keys):
            choice=r["choices"][key]
            color=colors[("both" if succ["wide"] else "neither") if same else succ[choice]]
            right.add_patch(Rectangle((xi-.49,yi-.46),.98,.92,facecolor=color,lw=0))
            right.text(xi,yi,"T" if choice=="tight" else "W",ha="center",va="center",fontsize=8,
                       color="#253741" if same else "white")
    right.set_xlim(-.5,len(keys)-.5)
    right.set_xticks(range(len(keys)),labels,fontsize=9)
    right.tick_params(axis="y",left=False)
    right.set_title("Which push did each method choose?",loc="left",weight="bold",fontsize=12,pad=13)
    right.legend(handles=[Patch(color=colors[k],label=l) for k,l in
                          [(True,"Sole winner"),(False,"Missed winner"),("both","Both succeed"),("neither","Both fail")]],
                 loc="upper center",bbox_to_anchor=(.5,-.12),frameon=False,ncol=2,fontsize=9)
    for ax in (left,right):
        ax.spines[["top","right","left"]].set_visible(False)
        ax.tick_params(length=0,pad=5)
    fig.suptitle("A more accurate block forecast and the push it selects",fontsize=17,weight="bold",x=.075,ha="left")
    fig.text(.075,.91,"Each row is a fresh start. T = tight push. W = wide push. True early pose is a hindsight check.",fontsize=10)
    fig.subplots_adjust(top=.825,bottom=.205,left=.075,right=.99,wspace=.16)
    fig.savefig(base/"decisions.png",dpi=170,bbox_inches="tight")
    plt.close(fig)

if __name__=="__main__":
    main()
