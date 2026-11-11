"""Descriptive new-state outcomes and fixed future-evidence effects."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[2];base=ROOT/'outputs/independent_cases_2026-11-11/mirror'
r=json.loads((base/'analysis.json').read_text());d=r['decision'];ran=r['evidence_comparison_ran']
fig,aa=plt.subplots(2,2 if ran else 1,figsize=(12 if ran else 9,7.7));axes=np.asarray(aa).reshape(-1)
origins=[(o,x) for o,x in d['origins'].items() if x.get('complete')]
x=np.arange(len(origins));w=.35
for i,p in enumerate((5,20)):
    vals=[100*t['candidate_means'][str(p)] for o,t in origins]
    axes[0].bar(x+(i-.5)*w,vals,w,label=f'Plan {p}',color=['#648cb4','#b48c52'][i])
axes[0].set_xticks(x,[o for o,t in origins]);axes[0].set(ylim=(0,110),ylabel='Native success on three continuations (%)',title='New starts: is there a useful choice?');axes[0].legend()
baselines=r['paired_evidence_baselines'] if ran else d
if not baselines.get('primary_panel_complete',True):
    means=[t for o,t in origins];n=len(means)
    baselines={'first_mean':sum(t['candidate_means']['5'] for t in means)/n,'always_twenty_mean':sum(t['candidate_means']['20'] for t in means)/n,
        'joint_mean':sum(t['joint_mean'] for t in means)/n,'bank_ceiling':sum(max(t['candidate_means'].values()) for t in means)/n} if n else {k:float('nan') for k in ('first_mean','always_twenty_mean','joint_mean','bank_ceiling')}
names=['Always 5','Always 20','Joint value','Bank ceiling'];keys=['first_mean','always_twenty_mean','joint_mean','bank_ceiling'];values=[100*baselines[k] for k in keys]
if ran:
    names+=['Predicted','Reencoded\nprediction','Actual\nevidence'];values += [100*d['evidence_cells'][e]['native_mean'] for e in ('native_prediction','reencoded_prediction','actual_endpoint_oracle')]
axes[1].bar(names,values,color=['#888888']*4+['#648cb4','#9178ae','#3f9470']);axes[1].set(ylim=(0,110),ylabel='Selected native utility (%)',title='Same candidate actions, fixed scorer' if ran else 'Existing choice rules and measured ceiling')
axes[1].tick_params(axis='x',labelrotation=25)
for i,v in enumerate(values):axes[1].text(i,v+1,f'{v:.1f}',ha='center',fontsize=8)
if ran:
    for ax,k,title,scale in zip(axes[2:],('rgb_mae','eef_position_error_m'),('Decoded image error (MAE /255)','Hand-position error (mm)'),(1,1000)):
        es=('native_prediction','reencoded_prediction','actual_endpoint_oracle');vs=[scale*r['forecast_errors_mean'][e][k] for e in es]
        ax.bar(['Predicted','Reencoded\nprediction','Actual\nevidence'],vs,color=['#648cb4','#9178ae','#3f9470']);ax.set(title=title,ylabel='Lower is closer to actual endpoint')
else:axes[1].text(.5,.98,'Future-evidence calls unrun: no candidate utility differences',transform=axes[1].transAxes,ha='center',va='top',fontsize=9)
fig.suptitle('Prospective independent starts: fixed actions and accurate-future control' if ran else 'Independent candidate comparison: measured choice opportunity',fontsize=13)
fig.text(.5,.015,'Four new reset seeds; at most24 task trials. Actual future is hindsight evidence, not an optimal-choice guarantee.' if ran else 'Four reset starts ×two plans ×three continuations. Further future-evidence inference was not launched.',ha='center',fontsize=8)
fig.tight_layout(rect=(0,.045,1,.94));fig.savefig(base/'comparison.png',dpi=160);plt.close(fig)
