"""Show the actual common contact and both continuous continuations at the two named starts."""
import json

import matplotlib.pyplot as plt
import numpy as np

from package_run import HERE,OUT,OLD


def main():
    fig,axes=plt.subplots(1,2,figsize=(9.3,3.7),sharey=True)
    for ax,i in zip(axes,(5003,5019)):
        paths=[OUT/"trial4/results"/f"{i}-tight-0",OLD/"rollouts/results"/f"{i}-wide-0"]
        recs=[json.loads((p/"result.json").read_text()) for p in paths]
        y=np.array([[step["block"][1]*1000 for step in r["trace"]] for r in recs])
        np.testing.assert_array_equal(y[0,:16],y[1,:16])
        ax.axhspan(65,75,alpha=.7,color="#dcebe3",label="Outer target")
        ax.axvline(16,color="#676c70",ls=":",lw=1)
        archived=json.loads((OLD/"rollouts/results"/f"{i}-tight-0/result.json").read_text())
        original_y=[1000*r["block"][1] for r in archived["trace"]]
        ax.plot(range(1,97),original_y,color="#797c8b",ls="--",lw=1.5,label="Original tight")
        if archived["first_hit"] is not None:
            t=archived["first_hit"]
            ax.scatter(t,original_y[t-1],marker="x",s=40,color="#555763",zorder=3)
        ax.plot(range(1,17),y[0,:16],color="#43494c",lw=2,label="Shared approach")
        for j,(name,color) in enumerate((("Tight after probe","#286490"),("Wide","#a3542e"))):
            ax.plot(range(16,97),y[j,15:],label=name,color=color,lw=2)
            if recs[j]["first_hit"] is not None:
                t=recs[j]["first_hit"]
                ax.scatter(t,y[j,t-1],marker="x",s=45,color=color,zorder=3)
            ax.annotate(f"{y[j,-1]:.1f}",(96,y[j,-1]),(-22,6 if j==1 else -15),
                        textcoords="offset points",color=color,fontsize=8,weight="bold")
        ax.set_title(f"Start {i}",loc="left",weight="bold",fontsize=12)
        ax.set_xlabel("Command step")
        ax.set_xticks([1,16,32,64,96])
        ax.spines[["top","right"]].set_visible(False)
    axes[0].set_ylabel("Actual sideways position (mm)")
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=5,frameon=False,fontsize=9)
    fig.subplots_adjust(left=.09,right=.985,bottom=.23,top=.90,wspace=.15)
    fig.savefig(HERE/"contact-and-continuations.png",dpi=160)


if __name__=="__main__":
    main()
