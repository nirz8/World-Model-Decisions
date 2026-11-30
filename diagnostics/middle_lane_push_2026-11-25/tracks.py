"""Plot actual block tracks and the frozen step-32 forecasts in side-aligned coordinates."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/"outputs"/HERE.name
plans=("tight","wide")
colors={"tight":"#34578b","wide":"#bb572a"}


def load(path):
    return json.loads(path.read_text())


def main():
    entries=load(OUT/"sealed-choices.json")["rows"]
    results=load(HERE/"results.json")["rows"]
    fig,axes=plt.subplots(4,2,figsize=(10,9.6),sharex=True,sharey=True)
    for axis,entry,result in zip(axes.flat,entries,results,strict=True):
        i=entry["origin"]
        basis=1000*np.array([1,entry["sign"]])
        statuses=[]
        for pi,p in enumerate(plans):
            trial=load(OUT/"rollouts/results"/f"{i}-{p}-0"/"result.json")
            pos=np.array([s["block"][:2] for s in trial["trace"]])*basis
            axis.plot(pos[:,0],pos[:,1],color=colors[p],lw=1.65)
            axis.scatter(*pos[31],color=colors[p],s=32,zorder=4,edgecolor="white",linewidth=.5)
            if entry["samples"]:
                for method,marker in (("both","x"),("command","+")):
                    pred=np.mean([np.array(s["poses"][method][pi]).mean(axis=0) for s in entry["samples"]],axis=0)*basis
                    axis.scatter(*pred,marker=marker,color=colors[p],s=45,lw=1.4,zorder=4)
            if trial["first_hit"] is not None:
                at=pos[trial["first_hit"]-1]
                axis.scatter(*at,marker="D",s=24,facecolor="white",edgecolor=colors[p],zorder=4)
            statuses.append(p+(" succeeded" if result["success"][p] else " failed"))
        post=np.asarray(trial["post"])*basis
        axis.add_patch(plt.Circle(post,12,color="#a3a6a6",alpha=.36))
        axis.axhline(75,color="#6f767c",ls="--",lw=1)
        axis.set_title(f'{i}     {"  /  ".join(statuses)}',loc="left",fontsize=9.6)
        axis.set_aspect("equal",adjustable="box")
        axis.set_xlim(-8,190)
        axis.set_ylim(-6,89)
        axis.grid(alpha=.12)
        axis.spines[["right","top"]].set_visible(False)
    legend=[Line2D([],[],color=colors[p],label=p.capitalize()+" path") for p in plans]
    legend += [Line2D([],[],marker=m,ls="",color="#35444e",label=l) for m,l in
               [("o","Actual at step 32"),("x","Corrected forecast"),("+","Command forecast"),("D","First post contact")]]
    fig.legend(handles=legend,loc="lower center",ncol=3,frameon=False,fontsize=9,bbox_to_anchor=(.5,.001))
    fig.suptitle("Which push clears the post and finishes in the lane?",x=.09,y=.99,ha="left",fontsize=15,weight="bold")
    fig.text(.09,.952,"Each track follows the block centre. The grey disc is the post. The dashed line is the lane edge.",fontsize=9)
    fig.supxlabel("Forward motion (mm)",y=.072,fontsize=10)
    fig.supylabel("Sideways position toward the bypass (mm)",x=.021,fontsize=10)
    fig.subplots_adjust(left=.085,right=.985,bottom=.132,top=.906,wspace=.16,hspace=.31)
    fig.savefig(HERE/"tracks.png",dpi=160,bbox_inches="tight")
    plt.close(fig)

if __name__=="__main__":
    main()
