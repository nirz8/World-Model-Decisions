"""Export a scientific summary of whole-start outcomes and matched evidence."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2];base=ROOT/'outputs/grasp_approaches_2026-11-12/mirror';r=json.loads((base/'analysis.json').read_text());d=r['decision']
plans=('base','late4','side_minus','side_plus');names=['Original','Delay close','Side minus','Side plus'];origins=[str(o) for o in (218,219,220,221) if str(o) in d['origins']]
fig,axes=plt.subplots(2,2,figsize=(12.5,8.5));ax=axes[0,0];matrix=np.array([[d['origins'][o]['means'][p] for p in plans] for o in origins])
ax.imshow(matrix,vmin=0,vmax=1,cmap='Blues',aspect='auto');ax.set_xticks(range(4),names,rotation=20);ax.set_yticks(range(len(origins)),origins);ax.set(title='Observed success by start and fixed plan',ylabel='Saved starting situation')
for i in range(len(origins)):
    for j in range(4):ax.text(j,i,f'{int(round(matrix[i,j]*3))}/3',ha='center',va='center',color='white' if matrix[i,j]>.6 else 'black',fontsize=12)
eligible=[str(o) for o in d['evidence_origins']];ax=axes[0,1]
cohort=eligible or origins
fixed=[sum(d['origins'][o]['means'][p] for o in cohort)/len(cohort) for p in plans]
uniform=sum(sum(d['origins'][o]['means'].values())/4 for o in cohort)/len(cohort);ceiling=sum(max(d['origins'][o]['means'].values()) for o in cohort)/len(cohort)
labels=names+['Uniform'];values=fixed+[uniform];colors=['#888888']*5
if eligible:
    labels+=['Predicted','Reencoded prediction','Actual endpoint'];values+=[d['evidence_cells'][e]['native_mean'] for e in ('native_prediction','reencoded_prediction','actual_endpoint_oracle')];colors+=['#608ab5','#ad8957','#38956b']
labels+=['Best in this bank'];values+=[ceiling];colors+=['#384960'];y=np.arange(len(labels));ax.barh(y,100*np.array(values),color=colors);ax.set_yticks(y,labels,fontsize=8);ax.invert_yaxis();ax.set(xlim=(0,110),xlabel='Selected native success (%)',title='Same actions; fixed scorer, different future evidence')
for i,value in enumerate(values):ax.text(100*value+1,i,f'{100*value:.1f}',va='center',fontsize=8)
for ax,key,title,scale in zip(axes[1].flat,('rgb_mae','eef_position_error_m'),('Decoded image error (MAE /255)','9D readout: hand-position error (mm)'),(1,1000)):
    es=('native_prediction','reencoded_prediction','actual_endpoint_oracle');raw=[r['forecast_errors_mean'][e][key] for e in es]
    if all(v is not None for v in raw):
        vals=np.array(raw)*scale;ax.bar(['Predicted','Reencoded\nprediction','Actual\nendpoint'],vals,color=['#608ab5','#ad8957','#38956b'])
        for i,v in enumerate(vals):ax.text(i,v,f'{v:.4f}' if scale==1 else f'{v:.1f}',ha='center',va='bottom',fontsize=9)
    else:ax.text(.5,.5,'No complete paired evidence cohort',transform=ax.transAxes,ha='center')
    ax.set(title=title,ylabel='Lower is closer to action-matched actual128 endpoint')
fig.suptitle('Grasp approach and timing: predicted versus actual future evidence',fontsize=14)
fig.text(.5,.012,'Four development starts; 36 new + 12 cached trials. Actual128 is hindsight evidence, not a learned predictor upgrade.',ha='center',fontsize=8)
fig.tight_layout(rect=(0,.04,1,.95));fig.savefig(base/'comparison.png',dpi=170);plt.close(fig)
