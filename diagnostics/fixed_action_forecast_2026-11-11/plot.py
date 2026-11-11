"""Descriptive scientific figure; no additional inference or selection tuning."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[2];base=ROOT/'outputs/fixed_action_forecast_2026-11-11'
r=json.loads((base/'analysis.json').read_text());assert r['status']=='completed'
fig,axes=plt.subplots(2,2,figsize=(11,7.6));axes=axes.reshape(-1)
d=r['decision'];names=list(d['cells']);values=[100*d['cells'][n]['native_mean'] for n in names]
labels=[f'Future {c["future_steps"]}\nValue {c["value_steps"]}' for c in d['cells'].values()]
axes[0].bar(labels,values,color=['#6b91ba','#6b91ba','#b38c54','#b38c54'])
axes[0].axhline(100*d['first_mean'],color='#606060',ls=':',label='Always standard plan')
axes[0].axhline(100*d['always_twenty_mean'],color='#25825a',ls='--',label='Always 20-step plan / bank ceiling')
axes[0].set(ylim=(0,70),ylabel='Native success on saved continuations (%)',title='Choice of fixed action plan')
for i,v in enumerate(values):axes[0].text(i,v+1,f'{v:.1f}%',ha='center',fontsize=9)
axes[0].legend(fontsize=7,loc='upper left')
for ax,metric,title in zip(axes[1:],('rgb_mae','normalized_proprio_mae','eef_position_error_m'),('Image error (MAE / 255)','Robot-state error (normalized MAE)','Hand-position error (mm)')):
    scale=1000 if metric=='eef_position_error_m' else 1
    vals=[scale*r['forecast_errors_mean'][str(f)][metric] for f in (1,20)]
    ax.bar(['Future 1','Future 20'],vals,color=['#6b91ba','#b38c54'],alpha=.65)
    for origin in (210,211,212,213):
        means=[scale*np.mean([x[metric] for x in r['forecast_errors'] if x['origin']==origin and x['future_steps']==f]) for f in (1,20)]
        ax.plot([0,1],means,'o-',ms=4,lw=1,alpha=.65,label=str(origin))
    ax.set(title=title,ylabel='Lower is closer to actual endpoint')
    ax.legend(title='Start',fontsize=7,title_fontsize=7)
fig.suptitle('Same eight action plans; changed future and value sampling',fontsize=13)
fig.text(.5,.015,'Four inspected starting states; only start 210 distinguishes task utility. 24 archived task outcomes; no new rollouts.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.05,1,.94));fig.savefig(base/'comparison.png',dpi=160);plt.close(fig)
