"""Compare measured post and lane clearances for both pushes at each start."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

HERE=Path(__file__).resolve().parent


def main():
    rows=json.loads((HERE/"results.json").read_text())["rows"]
    fig,axes=plt.subplots(1,2,figsize=(10.3,7.7),sharey=True)
    colors={"tight":"#2e5b8a","wide":"#bf662c"}
    for ax,field,label in zip(axes,["post_mm","final_lane_mm"],["Closest gap to post (mm)","Final margin inside lane (mm)"]):
        for y,row in enumerate(rows):
            vals={p:row["physical"][p][field] for p in colors}
            ax.plot(list(vals.values()),[y,y],c="#a2aeb7",lw=1,zorder=1)
            for p,c in colors.items():
                chosen=p==row["choices"]["both"]
                ax.scatter(vals[p],y+(-.08 if p=="tight" else .08),s=44,marker="o" if p=="tight" else "s",
                           color=c if chosen else "white",edgecolors=c,lw=1.35,zorder=3)
        ax.axvline(0,c="#464646",lw=1,ls="--")
        ax.set_xlabel(label,fontsize=10)
        ax.grid(axis="x",alpha=.13)
        ax.spines[["top","right","left"]].set_visible(False)
        ax.tick_params(axis="y",length=0)
    axes[0].set_yticks(range(len(rows)),[f"{r['origin']}    {r['angle_deg']:+d}°    {r['separation_mm']:.1f}    {r['side']}" for r in rows],fontsize=8.5)
    axes[0].set_ylim(len(rows)-.45,-.55)
    for k in range(1,len(rows)//2):
        for ax in axes: ax.axhline(2*k-.5,c="#e8ebed",lw=.7,zorder=0)
    handles=[Line2D([],[],ls="",marker="o" if p=="tight" else "s",markerfacecolor="white",markeredgecolor=c,label=p.title())
             for p,c in colors.items()]
    fig.legend(handles=handles,loc="lower center",bbox_to_anchor=(.6,0),ncol=2,frameon=False)
    fig.text(.035,.97,"Did each push clear the post and stay in the lane?",fontsize=17,weight="bold")
    fig.text(.035,.929,"Filled points mark the forecast’s choice. Negative values indicate penetration or a finish outside the lane.",fontsize=10)
    fig.text(.035,.888,"Start      Angle   Gap¹    Side",fontsize=8.8,weight="bold")
    fig.text(.035,.047,"¹ Initial sideways block-to-post separation (mm). All blocks start 39 mm from lane centre.",fontsize=8.2)
    fig.subplots_adjust(left=.215,right=.98,top=.865,bottom=.14,wspace=.15)
    fig.savefig(HERE/"clearances.png",dpi=170,bbox_inches="tight")
    plt.close(fig)


if __name__=="__main__":
    main()
