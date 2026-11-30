"""Show two fresh physical decisions with opposite successful branches."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
from PIL import Image


HERE=Path(__file__).resolve().parent
BANK=HERE.parents[1]/"outputs/cabinet_population_2026-11-29/results"


def plot(bank, cases, filename):
    fig,axes=plt.subplots(2,4,figsize=(12,5.6),width_ratios=(1,1,1,2.15),layout="constrained")
    for n,(case,winner) in enumerate(cases):
        base=bank/str(case)
        for ax,folder,label in zip(axes[n,:3],(base/"keep/prefix128",base/"keep/step32",base/"reseat/step32"),
                                   ("At choice","Keep · step 32","Re-seat · step 32")):
            ax.imshow(Image.open(folder/"robot0_eye_in_hand.png"))
            ax.set(xticks=[],yticks=[])
            if n==0:
                ax.set_title(label)
        axes[n,0].set_ylabel(f"{case}\n{winner}",fontsize=12)
        ax=axes[n,3]
        for p,color in (("keep","#12667a"),("reseat","#ac550e")):
            t=json.loads((base/p/"result.json").read_text())["trace"]
            ax.plot([z["t"] for z in t],[100*z["opening"] for z in t],label=p.capitalize(),color=color,lw=2)
        ax.axhline(90,ls=":",color="#944d67")
        ax.axvline(32,ls=":",color="#777")
        ax.set(ylim=(-5,108),xlim=(0,166),ylabel="Door opening (%)")
        if n==0:
            ax.set_title("Actual door motion")
            ax.legend(frameon=True,framealpha=.95,loc="upper left",bbox_to_anchor=(.02,.82))
        else:
            ax.set_xlabel("Commands after the choice")
        ax.grid(axis="y",alpha=.16)
    fig.savefig(HERE/filename,dpi=145)
    plt.close(fig)


if __name__=="__main__":
    plot(BANK,((6202,"Re-seat wins"),(6207,"Keep wins")),"opposite-cases.png")
    plot(HERE.parents[1]/"outputs/cabinet_bank_2026-11-29/results",
         ((6413,"Re-seat wins"),(6409,"Keep wins")),"qualification-opposites.png")
