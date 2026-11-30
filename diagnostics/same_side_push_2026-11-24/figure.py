"""Show two paired trials with their recorded paths and physical outcomes."""
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/wmd-same-side-push-mpl')
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Circle
import numpy as np
from analyze import HERE, PLANS, directory, read


def main():
    rows=read(HERE/'results.json')['cases']
    examples=[]
    for group in ('tight_only','wide_only','neither','both'):
        candidates=[r for r in rows if r['group']==group]
        match=next((r for r in candidates if r['picks']['camera']!=r['picks']['command']),next(iter(candidates),None))
        if match is not None:examples.append(match)
    if len(examples)==1:examples.append(rows[1])
    fig,axes=plt.subplots(1,2,figsize=(8.8,3.9),layout='constrained',sharey=True)
    colors={'tight':'#007878','wide':'#AA4C21'}
    for ax,row in zip(axes,examples[:2]):
        for name in PLANS:
            r=read(directory(row['seed'],name)/'result.json')
            trace=np.array([np.mean(r['initial']['truth'],axis=0)]+[p['block'][:2] for p in r['trace']])*1000
            ax.plot(*trace.T,color=colors[name],ls='-' if name=='tight' else '--',lw=2.2,
                    label=name.title()+(' · finished' if r['success'] else ' · failed'))
            ax.scatter(*trace[32],s=29,color=colors[name],edgecolor='white',linewidth=.6,zorder=3)
            ax.scatter(*trace[-1],s=32,color=colors[name],marker='x',zorder=3)
        post=np.array(r['post'])*1000
        ax.add_patch(Circle(post,12,color='#697F49',zorder=2))
        ax.text(*post,'post',ha='center',va='center',fontsize=8,color='white')
        ax.axvline(105,color='#505666',ls=':',lw=1)
        ax.axhspan(-75,75,color='#E2EBEF',alpha=.55,zorder=-2)
        for y in (-75,75):ax.axhline(y,color='#A9B9BD',lw=.8)
        ax.set(xlim=(-9,205),ylim=(-105,105),xlabel='Forward position (mm)')
        ax.set_title('Start '+str(row['seed'])+' · '+{'tight_only':'only tight finished','wide_only':'only wide finished','both':'both finished','neither':'neither finished'}[row['group']],fontsize=11)
        ax.set_aspect('equal')
        ax.legend(loc='upper left',fontsize=8,frameon=False)
        for spine in ('top','right'):ax.spines[spine].set_visible(False)
    axes[0].set_ylabel('Sideways position (mm)')
    fig.suptitle('Two routes on the same side of the post',fontsize=15,fontweight='bold')
    fig.supxlabel('Dots show the block centre at step 32. Crosses show the final position. Shading marks the allowed lane for the final centre.\nThe entire block must pass the dotted finish line without touching the post.',fontsize=8)
    fig.savefig(HERE/'same-side-paths.png',dpi=150,facecolor='white')
    plt.close(fig)


if __name__=='__main__':main()
