"""Show the held-out accuracy/choice result and one pre-specified illustrative origin."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from evaluate import HERE,read
from late_evaluate import BANK,OPTIONS
from right_confirm import PHASE

r=read(HERE/(PHASE+"-confirmation-results.json"));a=r["all"];m=read(HERE/(PHASE+"-mechanism.json"))
grid=read(HERE/(PHASE+"-grid-choices.json"))
case=next((x for x in m["records"] if x["gain"]==1),next((x for x in m["records"] if x["gain"]==-1),None))
sid=case["seed"] if case is not None else next(x["seed"] for x in r["records"] if sum(x["actual"])==1)
fig=plt.figure(figsize=(13.3,4.8),layout="constrained");g=fig.add_gridspec(1,3,width_ratios=(.8,1.25,1.3))
p,q,t=[fig.add_subplot(g[0,j]) for j in range(3)]
errs=[a["gap_mae32_to_actual64_points"],a["gap_mae64_to_actual64_points"]]
cols=["#8896a3","#19766d"]
p.barh([0,1],errs,color=cols,height=.55);p.set_yticks([0,1],["32 commands","64 commands"]);p.invert_yaxis()
for j,v in enumerate(errs):p.text(v+.08,j,f"{v:.2f}",va="center",fontsize=10)
p.set_xlim(0,max(errs)*1.30);p.set_title("Error at command 64",loc="left")
p.set_xlabel("Opening difference error\n(percentage points)")
names=["32-command forecast","64-command forecast","Direct binary outcome","Direct peak opening","Peak + Cosmos views","Peak + exchanged views"]
keys=["grid32","grid64","binary","peak","peak_five","peak_exchanged"];v=[a["completions"][k] for k in keys]
q.barh(range(len(v)),v,color=[*cols,"#7890a5","#46638a","#528a82","#7a9995"],height=.58)
q.set_yticks(range(len(v)),names);q.invert_yaxis()
q.set_xlim(0,64);q.axvline(a["attainable"],ls=":",color="#333")
q.set_xlabel(f"Successful choices (of 64 starts)\n{a['attainable']} were achievable")
q.set_title("Which plans succeeded?",loc="left")
for i,n in enumerate(v):q.text(n-.45,i,str(n),ha="right",va="center",color="white",weight="bold")
pred=np.array(grid[str(sid)]["values"])
for j,(name,col) in enumerate(zip(OPTIONS,("#225781","#a74f20"))):
    trace=read(BANK/str(sid)/name/"result.json")["trace"]
    lbl="Continue straight" if name=="continue" else "Turn away"
    t.plot([x["t"] for x in trace],[100*x["opening"] for x in trace],lw=2,color=col,label=lbl)
    t.scatter([32,64],pred[j,[2,3]]*100,marker="o",facecolors="white",edgecolors=col,linewidth=1.6,zorder=4)
t.axhline(90,ls="--",color="#777",lw=1);t.grid(axis="y",alpha=.16)
t.set(xlim=(0,82),xlabel="Commands after the wrist choice",ylabel="Door opening (%)")
t.set_title(f"Start {sid} · circles are predictions",loc="left")
t.legend(fontsize=8,frameon=False,loc="lower right")
for ax in (p,q):
    ax.spines[["top","right","left"]].set_visible(False);ax.tick_params(axis="y",length=0)
fig.savefig(HERE/"confirmation-results.png",dpi=155)
