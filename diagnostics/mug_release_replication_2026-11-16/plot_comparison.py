"""Outcome matrix: correlated candidates remain grouped by originating state."""
import json,os
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR','/tmp/wmd-mug-plot')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
a=json.loads((ROOT/'diagnostics/mug_release_native_reach_2026-11-16/evidence/final-report.json').read_text());b=json.loads((ROOT/'diagnostics/mug_release_replication_2026-11-16/evidence/final-report.json').read_text())
fig,axs=plt.subplots(1,2,figsize=(10,6.8),sharey=False,gridspec_kw={'bottom':.17,'top':.81,'wspace':.25});plans=['here','lower15','inward30']
for ax,report,title in zip(axs,[a,b],['Development: fixed 4/8; actual future 5/8','Independent: fixed 6/8; actual future 6/8']):
 panels=report['panel']['panels'];data=np.array([[int(p['outcomes'][c]) for c in plans] for p in panels]);ax.imshow(data,cmap=ListedColormap(['#e7bcc0','#94c9ad']),vmin=0,vmax=1,aspect='auto')
 choices={p['origin']:p['plan'] for p in report['panel']['all_complete_origins']['actual64_future']['choices']}
 for i,p in enumerate(panels):
  for k,c in enumerate(plans):ax.text(k,i,'success' if data[i,k] else 'failure',ha='center',va='center',fontsize=9)
  col=plans.index(choices[p['origin']]);ax.plot(col+.32,i,'o',color='black',markersize=5)
  if not p['held']:ax.text(2.47,i,'*',ha='right',va='center',fontsize=17)
 ax.set_xticks(range(3),['Release here','Lower','Inward']);ax.xaxis.tick_top();ax.set_yticks(range(8),[str(p['origin']) for p in panels]);ax.set_ylabel('Originating state');ax.set_title(title,pad=34,fontsize=11);ax.set_xticks(np.arange(-.5,3),minor=True);ax.set_yticks(np.arange(-.5,8),minor=True);ax.grid(which='minor',color='white',linewidth=2);ax.tick_params(which='minor',bottom=False,left=False);ax.spines[['left','right','top','bottom']].set_visible(False)
fig.suptitle('One future-information rescue, no independent repetition',fontsize=15)
fig.legend(handles=[Line2D([0],[0],marker='o',color='black',linestyle='None',label='Choice using actual +64 future (hindsight)')],loc='lower center',bbox_to_anchor=(.5,.055),frameon=False)
fig.supxlabel('Fixed reference always chooses inward. * Nominal holding check failed; all outcomes retained.',fontsize=10,y=.025)
dest=Path(__file__).parent/'evidence/comparison';fig.savefig(dest.with_suffix('.png'),dpi=180);fig.savefig(dest.with_suffix('.pdf'))
