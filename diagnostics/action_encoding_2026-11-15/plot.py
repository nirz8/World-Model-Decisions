"""Standalone descriptive figure; four originating states, not72 independent cases."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[2]
b=ROOT/'outputs/action_encoding_2026-11-15';d=json.loads((b/'analysis.json').read_text())
reps=('raw','command_only','permuted');labels=('Original code','From commands','Rearranged copies');colors=('#3b6fb6','#d87824','#799a78')
fig,axes=plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
x=np.arange(4);width=.24
for i,(rep,label,color) in enumerate(zip(reps,labels,colors)):
    vals=[next(r[rep] for r in d['effect_error_by_origin'] if r['origin']==o)*1000 for o in (210,211,212,213)]
    axes[0,0].bar(x+(i-1)*width,vals,width,label=label,color=color)
    samples=[[r['eef_effect_error_m']*1000 for r in d['action_effect_rows'] if r['origin']==o and r['representation']==rep] for o in (210,211,212,213)]
    axes[0,0].errorbar(x+(i-1)*width,vals,yerr=np.array([[v-min(s) for v,s in zip(vals,samples)],[max(s)-v for v,s in zip(vals,samples)]]),fmt='none',color='black',capsize=2,linewidth=.7)
    for ax,metric,scale in ((axes[0,1],'eef_position_error_m',1000),(axes[1,0],'rgb_mae',100)):
        rows=[r for r in d['fidelity_rows'] if r['representation']==rep]
        means=[np.mean([r[metric] for r in rows if r['origin']==o])*scale for o in (210,211,212,213)]
        ax.bar(i,np.mean(means),color=color,width=.6)
        ax.scatter(np.full(4,i),means,s=16,color='black',zorder=5)
axes[0,0].set_xticks(x,[210,211,212,213]);axes[0,0].set_ylabel('Error in plan-to-plan hand movement (mm)');axes[0,0].set_title('Primary: predicting the difference between plans')
zero=[np.mean([r['actual_effect_size_m'] for r in d['action_effect_rows'] if r['origin']==o])*1000 for o in (210,211,212,213)]
axes[0,0].plot(x,zero,'kx--',label='Predict no difference',linewidth=1)
axes[0,0].legend(fontsize=8)
axes[0,1].set_title('Absolute hand-position error');axes[0,1].set_ylabel('mm; dots are origin means')
axes[1,0].set_title('Image error against saved actual endpoint');axes[1,0].set_ylabel('Mean RGB error (% of full scale)')
for ax in (axes[0,1],axes[1,0]):ax.set_xticks(np.arange(3),labels,rotation=12)
axes[1,1].bar(np.arange(3),[d['chosen_saved_successes'][r] for r in reps],color=colors,width=.6)
axes[1,1].set_xticks(np.arange(3),labels,rotation=12);axes[1,1].set_ylim(0,12);axes[1,1].set_ylabel('Reused continuation successes /12');axes[1,1].set_title('Choices: descriptive development-bank result')
axes[1,1].axhline(6,color='black',linestyle='--',linewidth=1,label='Best fixed plan / bank ceiling');axes[1,1].legend(fontsize=8)
fig.suptitle('Same commands, different internal action representations\nEight saved plans, four previously inspected starting states',fontsize=13)
out=ROOT/'diagnostics/action_encoding_2026-11-15/evidence/comparison.png';fig.savefig(out,dpi=160);plt.close(fig)
print(out)
