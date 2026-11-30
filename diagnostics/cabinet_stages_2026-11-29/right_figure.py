"""Show the physical depth reversal and the independent choice counts in one figure."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from evaluate import HERE,read
from right_challenge import PHASE

cases=read(HERE/(PHASE+".json"));audit=read(HERE/(PHASE+"-audit.json"))["records"]
choice=read(HERE/(PHASE+"-augmented-grid-results.json"))["all"];broad=read(HERE/(PHASE+"-grid-results.json"))["all"]
fig,(a,b)=plt.subplots(1,2,figsize=(11.8,4.7),layout="constrained",gridspec_kw={"width_ratios":[1.1,1]})
markers={"Only straight":("o","#225781"),"Only turn":("v","#af5829"),"Both finish":("D","#29816e"),"Both fail":("x","#747577")}
seen=set()
for c,r in zip(cases,audit):
    assert r["seed"]==c["seed"];x=c["depth_mm"];p,q=r["continue"],r["steer"]
    y=100*(p["peak"]-q["peak"])
    name={(True,False):"Only straight",(False,True):"Only turn",(True,True):"Both finish",(False,False):"Both fail"}[p["first"] is not None,q["first"] is not None]
    mark,color=markers[name]
    a.scatter(x,y,marker=mark,c=color,s=46,alpha=.82,label=name if name not in seen else None,zorder=2)
    seen.add(name)
a.axhline(0,ls=":",color="#666");a.grid(axis="y",alpha=.16)
a.set(xlabel="Commanded approach depth (mm)",ylabel="Peak opening difference, straight minus turn (points)",
      title="What happened under the two wrist actions")
a.legend(frameon=False,fontsize=9,ncol=2)
c=choice["completions"]
names=["Broad-bank direct","Depth-informed direct","Depth direct + raw Cosmos","Depth direct + exchanged pictures","Depth direct + calibrated Cosmos","Depth direct + matched predictor"]
vals=[broad["completions"]["direct"],c["direct"],c["five"],c["exchanged"],c["corrected"],c["no_generated"]]
cols=["#778b9b","#46638a","#5f8e88","#839e98","#19766d","#46638a"]
b.barh(range(len(names)),vals,height=.57,color=cols)
b.set_yticks(range(len(names)),names);b.invert_yaxis()
b.set(xlim=(0,24.5),xlabel="Completions across 24 independent starts",title="Which methods picked a successful action?")
for i,v in enumerate(vals):
    b.text(v-.2 if v else .2,i,str(v),va="center",ha="right" if v else "left",color="white" if v else "black",fontweight="bold")
b.axvline(choice["attainable"],ls=":",color="black",lw=1.4)
b.text(choice["attainable"]+.2,-.38,"Attainable",fontsize=8,ha="left",va="center")
b.spines[["top","right","left"]].set_visible(False);b.tick_params(axis="y",length=0)
fig.savefig(HERE/"right-challenge-results.png",dpi=150)
