"""Plot both commissioned alternatives in table coordinates beside the recorded final views."""
import json
import os

os.environ.setdefault('MPLCONFIGDIR','/tmp/wmd-steered-push-mpl')
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Circle
import numpy as np

from run import HERE,LOCAL,SIDES


def main():
    model=json.loads((HERE/'calibrated.json').read_text())
    source=LOCAL/model['based_on']/'results'
    colors={'left':'#147D81','right':'#BD511B'}
    fig,axes=plt.subplots(2,2,figsize=(8.0,6.3),height_ratios=[1,.81],layout='constrained')
    for col,seed in enumerate((4400,4401)):
        ax=axes[0,col]
        for side in SIDES:
            trial=source/f'{seed}-{side}-0'
            r=json.loads((trial/'result.json').read_text())
            trace=np.array([np.mean(r['initial']['truth'],axis=0)]+[p['block'][:2] for p in r['trace']])*1000
            color=colors[side]
            ax.plot(*trace.T,color=color,lw=2.1,label=side.title()+(' · finished' if r['success'] else ' · failed'))
            ax.scatter(*trace[32],s=26,c=color,edgecolor='white',zorder=3)
            if r['success']:
                with np.load(trial/'obs96.npz') as obs:
                    axes[1,col].imshow(obs['robot0_agentview_left_image'][::-1],interpolation='nearest')
                axes[1,col].set_title('Final camera view · '+side+' push',fontsize=10)
                axes[1,col].axis('off')
        post=np.array(r['post'])*1000
        ax.add_patch(Circle(post,12,facecolor='#687D54'))
        ax.text(*post,'post',ha='center',va='center',color='white',fontsize=8)
        ax.axvline(105,ls='--',color='#505963',lw=1)
        ax.text(108,-73,'finish',fontsize=8,color='#3F4752')
        ax.set(xlim=(-10,205),ylim=(-80,80),xlabel='Forward distance (mm)',ylabel='Sideways (mm)')
        ax.set_aspect('equal'); ax.set_title('Post on the '+('left' if post[1]>0 else 'right'),fontweight='bold')
        ax.legend(loc='upper left',frameon=False,fontsize=8)
        for spine in ('top','right'):ax.spines[spine].set_visible(False)
    fig.suptitle('Steering changes which push can finish',fontsize=16,weight='bold')
    fig.supxlabel('Lines track the centre of the block. Dots show step 32. Success requires the whole block to finish without touching the post.',fontsize=8)
    fig.savefig(HERE/'mirrored-pushes.png',dpi=150,facecolor='white')
    plt.close(fig)


if __name__=='__main__': main()
