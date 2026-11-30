"""Show the accuracy and decision results together, one row per fresh mirror pair."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE=Path(__file__).resolve().parent

def main():
    data=json.loads((HERE/"results.json").read_text())
    rows=data["rows"]; pairs=data["pairs"]
    fig,(ax,labels)=plt.subplots(1,2,figsize=(11.2,5.8),sharey=True,gridspec_kw={"width_ratios":[1.5,1]})
    handles=[]
    for label,key,color,mark in [("Symmetric forecast","symmetric","#81849b","o"),
                                 ("Side-aware forecast","side","#007f8a","s"),
                                 ("Actual difference","actual","#202a32","D")]:
        for j,q in enumerate(pairs):
            x=q["actual"] if key=="actual" else q["predicted"].get(key)
            if x is not None:
                ax.scatter(x,j+{"symmetric":-.11,"side":0,"actual":.11}[key],marker=mark,color=color,s=35,zorder=3)
        handles.append(Line2D([],[],ls="",marker=mark,color=color,label=label))
    ax.axvline(0,ls="--",color="#a1a8ae",lw=1)
    ax.set_xlabel("Right minus left, measured toward the bypass (mm)",fontsize=10)
    ax.set_title("Wide push at step 32",loc="left",fontsize=12,weight="bold",pad=12)
    ax.grid(axis="x",color="#e6e9eb")
    ax.set_yticks(range(len(pairs)),[f'{q["starts"][0]} / {q["starts"][1]}' for q in pairs],fontsize=9)
    ax.set_ylim(len(pairs)-.45,-.55);ax.tick_params(axis="y",length=0)
    ax.spines[["left","top","right"]].set_visible(False)
    for j in range(len(pairs)):
        for k,r in enumerate(rows[2*j:2*j+2]):
            win=[p for p,v in r["success"].items() if v]
            text=("both finish" if len(win)==2 else ("both fail" if not win else win[0]+" only"))
            chosen=r["choices"]["side"]
            labels.text(k,j,f'{text}\nchose {chosen}',ha="center",va="center",fontsize=8.8,
                        color="#196653" if len(win)==1 and chosen in win else ("#9f392d" if len(win)==1 else "#505b65"))
    labels.set_xlim(-.55,1.55);labels.set_xticks([0,1],["Right bypass","Left bypass"])
    labels.xaxis.tick_top();labels.tick_params(axis="both",length=0,labelleft=False)
    labels.spines[:].set_visible(False)
    for j in range(len(pairs)-1):
        labels.axhline(j+.5,color="#e7e9ec",lw=.7)
    fig.suptitle("Does predicting the difference between sides help choose the push?",x=.045,ha="left",fontsize=16,weight="bold")
    fig.legend(handles=handles,ncol=3,loc="lower center",bbox_to_anchor=(.47,.005),frameon=False,fontsize=9)
    fig.subplots_adjust(left=.14,right=.99,top=.82,bottom=.18,wspace=.08)
    fig.savefig(HERE/"mirror-decisions.png",dpi=165,bbox_inches="tight");plt.close(fig)

if __name__=="__main__":
    main()
