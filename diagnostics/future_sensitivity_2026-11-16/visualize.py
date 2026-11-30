"""Plot the measured 2-action by 2-future score tables; no illustrative data."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).parent
d=json.loads((root/'evidence/final-report.json').read_text())
fig,axes=plt.subplots(1,4,figsize=(16,5))
fig.subplots_adjust(left=.06,right=.99,bottom=.25,top=.80,wspace=.42)
for ax,row in zip(axes,d['origins']):
    c=row['conditions'];own=c['own']['mean_scores'];swap=c['swap_all']['mean_scores']
    matrix=np.array([[own['5'],swap['5']],[swap['20'],own['20']]])
    centered=matrix-matrix.mean();lim=max(float(np.max(abs(centered))),1e-7)
    ax.imshow(centered,cmap='BrBG',vmin=-lim,vmax=lim)
    for i in range(2):
        for j in range(2):ax.text(j,i,f'{matrix[i,j]:.6f}',ha='center',va='center',fontsize=12,
            color='white' if abs(centered[i,j])>.7*lim else '#172c35',fontweight='bold')
    ax.set_xticks([0,1],['Future A','Future B']);ax.set_yticks([0,1],['Action A','Action B'])
    ax.tick_params(length=0,labelsize=10)
    choice=lambda p:'A' if p==5 else 'B'
    ax.set_title(f"Saved case {row['origin']}\nMatched: {choice(c['own']['choice'])}    Swapped: {choice(c['swap_all']['choice'])}",fontsize=12,pad=14)
    ax.set_xlabel('Supplied saved future',fontsize=10)
fig.suptitle('Does the score follow the action or the supplied future?',fontsize=17)
fig.text(.5,.035,'Means of 3 matched scoring repeats. A/B are saved plans 5/20. Colors show within-case score differences, each on its own scale.\nThese values are not calibrated success probabilities. Swapped futures are diagnostic inputs, not improved predictions.',ha='center',fontsize=10)
fig.savefig(root/'evidence/score-cross.png',dpi=170,bbox_inches='tight');plt.close(fig)
