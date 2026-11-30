"""Plot one reproducible example using the actual saved camera frames and contact traces."""
import json
import os
from pathlib import Path

import numpy as np

os.environ.setdefault('MPLCONFIGDIR','/tmp/wmd-push-plot')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import patches

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'outputs'/HERE.name/'pilot01'/'results'
CAM='robot0_agentview_left_image'
COLORS={'left':'#006F72','right':'#AA4C16'}


def figure():
    cases=json.loads((HERE/'results.json').read_text())['cases']
    mixed=[k for k,c in cases.items() if len(set(c['outcomes'].values()))==2]
    seed=int(mixed[0] if mixed else next(iter(cases)))
    fig=plt.figure(figsize=(10,5.8),layout='constrained')
    gs=fig.add_gridspec(2,3,width_ratios=[1,1,1.42])
    plot=fig.add_subplot(gs[:,2])
    for i,side in enumerate(('left','right')):
        trial=BASE/f'{seed}-{side}-0'
        data=json.loads((trial/'result.json').read_text())
        color=COLORS[side]
        for j,step in enumerate((32,96)):
            ax=fig.add_subplot(gs[i,j])
            with np.load(trial/f'obs{step}.npz') as snap:
                ax.imshow(snap[CAM][::-1],interpolation='nearest')
            if i==0:
                ax.set_title('Early view · step 32' if j==0 else 'Final view · step 96',loc='left',fontsize=12)
            if j==0:
                ax.set_ylabel(side.title()+' push',color=color,fontsize=12,weight='bold')
            else:
                diagnosis='Finished' if data['success'] else 'Hit the post' if data['first_hit'] else 'Missed the finish'
                ax.text(.03,.04,diagnosis,transform=ax.transAxes,color='white',fontsize=9,
                        bbox=dict(boxstyle='round,pad=.28',facecolor='#17232B',edgecolor='none',alpha=.9))
            ax.set_xticks([]); ax.set_yticks([])
            for s in ax.spines.values(): s.set_visible(False)
        trace=np.array([np.mean(data['initial']['truth'],axis=0)]+[s['block'][:2] for s in data['trace']])*1000
        marks=1000*np.array(data['endpoint']['truth'])
        axis=marks[1]-marks[0]
        axis/=np.linalg.norm(axis)
        normal=np.array([-axis[1],axis[0]])
        corners=[marks.mean(axis=0)+30*x*axis+18*y*normal for x,y in ((-1,-1),(-1,1),(1,1),(1,-1))]
        plot.add_patch(patches.Polygon(corners,fill=False,edgecolor=color,linewidth=1,alpha=.65))
        plot.plot(trace[:,0],trace[:,1],color=color,lw=2.5,alpha=.9,label=side.title()+' push')
        plot.scatter(*trace[32],color=color,s=28,edgecolor='white',linewidth=.7,zorder=5)
        plot.scatter(*trace[-1],color=color,marker='x',s=46,zorder=5)
    post=np.array(data['post'])*1000
    plot.add_patch(patches.Circle(post,12,color='#667A4E',alpha=.8))
    plot.annotate('Post',post,color='white',fontsize=8,ha='center',va='center')
    plot.axvline(105,color='#343A44',ls='--',lw=1.2)
    plot.text(108,-64,'Finish line',rotation=90,ha='left',va='bottom',fontsize=9)
    plot.set(xlim=(-9,161),ylim=(-80,80),xlabel='Forward motion (mm)',ylabel='Sideways motion (mm)')
    plot.axhline(0,color='#C7CFD1',lw=.8,zorder=0)
    plot.set_aspect('equal');plot.set_title('Block centre from above',loc='left',fontsize=12)
    plot.legend(loc='upper left',frameon=False)
    for s in ('top','right'):plot.spines[s].set_visible(False)
    fig.suptitle(f'Two pushes from the same start · {seed}',fontsize=16,fontweight='bold')
    fig.supxlabel('Outlines and dots show the block at step 32. Crosses mark the final centres. A block edge can hit the post even when its centre passes to one side.',fontsize=8.5)
    fig.savefig(HERE/'push-example.png',dpi=145,facecolor='white')
    plt.close(fig)
    print('Example',seed)


if __name__=='__main__':
    figure()
