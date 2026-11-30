"""Plot the fresh paired comparison and a measured reversal, if one occurred."""
import json

import matplotlib.pyplot as plt
import numpy as np

from package_run import HERE, OUT


def main():
    result = json.loads((HERE/"results.json").read_text())
    summary = result["summary"]
    total = summary["all"]
    strict = total["subgroups"]["strict_swap"]["cases"]
    rescued = total["contrasts"]["side_tail_vs_side"]["fixes"]
    examples = [case for case in strict if case in rescued] or strict or total["subgroups"]["oracle_reversal"]["cases"]
    fig, panels = plt.subplots(1,2 if examples else 1,figsize=(10.4 if examples else 6,3.8),squeeze=False)
    ax = panels[0][0]
    x = np.arange(2)
    methods = [("side","Early","#b99b62"),("side_tail","Finish","#397e79"),("direct_components","Direct","#74819b")]
    for j,(m,name,color) in enumerate(methods):
        heights = [summary[g]["completed"][m] for g in ("balanced","enriched")]
        bars = ax.bar(x+(j-1)*.24,heights,.22,label=name,color=color)
        ax.bar_label(bars,padding=-13,fontsize=9,color="white",weight="bold")
    for j,g in enumerate(("balanced","enriched")):
        cap = summary[g]["ceilings"]["attainable"]
        ax.plot([j-.38,j+.38],[cap,cap],ls="--",lw=1,color="#323841",label="Attainable" if j==0 else None)
    ax.set_xticks(x,["Original mix","Positive-angle mix"])
    ax.set_ylabel("Successful choices (32 per group)")
    ax.set_ylim(0,max(summary[g]["ceilings"]["attainable"] for g in ("balanced","enriched"))+4)
    ax.set_title("Choices on new starts",loc="left",weight="bold",fontsize=13)
    ax.legend(frameon=False,ncol=4,loc="upper center",bbox_to_anchor=(.5,-.12),fontsize=8)
    if examples:
        i,g = examples[0]
        c = 60 if g=="inner" else 70
        ax2 = panels[0][1]
        ax2.axhspan(c-5,c+5,color="#dcece5",label="Target")
        for p,color in (("tight","#286490"),("wide","#a3542e")):
            d = OUT/"rollouts/results"/f"{i}-{p}-0"
            trace = json.loads((d/"result.json").read_text())["trace"][31:]
            sg = int(np.sign(np.load(d/"commands.npy")[8,1]))
            ys = [1000*sg*t["block"][1] for t in trace]
            ax2.plot(range(32,97),ys,label=p.title(),color=color,lw=2)
            ax2.scatter([32,96],[ys[0],ys[-1]],s=18,color=color)
        ax2.set_title(f"Start {i}, {g} target",loc="left",weight="bold",fontsize=13)
        ax2.set_ylabel("Recorded block centre (mm)")
        ax2.set_xlabel("Command step")
        ax2.set_xticks([32,48,64,80,96])
        ax2.legend(frameon=False,fontsize=9,ncol=3)
    for panel in panels[0]:
        panel.spines[["top","right"]].set_visible(False)
    fig.subplots_adjust(left=.08,right=.985,top=.9,bottom=.22,wspace=.36)
    fig.savefig(HERE/"fresh-choices.png",dpi=170)


if __name__=="__main__":
    main()
