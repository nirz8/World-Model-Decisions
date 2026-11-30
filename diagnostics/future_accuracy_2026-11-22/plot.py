"""Static research plots from audited results; no model or simulator work."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
D=Path(__file__).resolve().parent/'evidence'
r=json.loads((D/'final-report.json').read_text());C=['native','bridge','actual']
labels=['Original\nprediction','Reencoded\nprediction','Recorded\nreal future'];colors=['#64748b','#d99a2b','#127c71']
fig,axes=plt.subplots(1,3,figsize=(13,4.3))
for i,(field,title,ylabel) in enumerate([('rgb_mae','Image error ↓','Mean absolute error (0–1)'),('eef_position_error_mm','Hand-position error ↓','Millimeters')]):
 vals=[r['fidelity_means'][c][field] for c in C]
 axes[i].bar(range(3),vals,color=colors,width=.62)
 axes[i].set_xticks(range(3),labels);axes[i].set_ylabel(ylabel);axes[i].set_title(title)
 axes[i].set_ylim(0,max(vals)*1.22)
 for j,v in enumerate(vals):axes[i].text(j,v+max(vals)*.03,f'{v:.4f}' if i==0 else f'{v:.2f}',ha='center',fontsize=10)
ax=axes[2]
for j,c in enumerate(C):
 row=r['decision']['conditions'][c][0];assert row['origin']==210
 ax.scatter(np.array([j-.10,j,j+.10]),np.array(row['seed_margins'])*1000,s=34,color=colors[j],alpha=.7)
 ax.plot([j-.22,j+.22],[row['margin_20_minus_5']*1000]*2,color=colors[j],lw=3)
ax.axhline(0,color='#111827',lw=1);ax.set_xticks(range(3),labels);ax.set_ylabel('Score(B) − score(A), ×1,000')
ax.set_title('Case 210: preference for better plan ↑')
for a in axes:
 a.spines[['right','top']].set_visible(False);a.grid(axis='y',alpha=.15);a.set_axisbelow(True)
fig.suptitle('Does more accurate future evidence improve the choice?',fontsize=15,y=1.01)
fig.text(.5,-.04,'Errors: all 24 saved candidate/sample entries. Preference: one informative start; dots are scoring repeats, lines are means.\nPositive score gap favors B (3/3 saved successes); negative favors A (1/3). These are not success probabilities.',ha='center',fontsize=10)
fig.tight_layout();fig.savefig(D/'accuracy-and-ranking.png',dpi=170,bbox_inches='tight');plt.close(fig)
