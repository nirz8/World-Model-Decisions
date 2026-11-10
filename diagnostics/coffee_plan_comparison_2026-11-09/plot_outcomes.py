"""Post-outcome scientific figures from the independently audited completed bank."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_plan_evidence import lines,read
from wmd.pilot_exchange import publish


def main():
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    output=ROOT/'outputs/coffee_plan_final_2026-11-09/grasp-01'
    completed=read(output/'completed-comparison.json')
    assert completed['status']=='completed' and completed['analysis']['arrays_independently_checked']
    source=ROOT/'outputs/coffee_plan_followup_2026-11-09/grasp-01/mirror'
    run=source/'grasp-01';result=read(run/'result.json')
    matrix=[];origins=[210,211,212,213]
    for o in origins:
        s=result['summary']['origins'][str(o)]
        assert s['complete_primary_panel'] and all(type(x) is bool for x in s['feedback_control_outcomes'])
        matrix.append([sum(s['candidate_outcomes'][str(c)]) for c in [195,196,197]]+[sum(s['feedback_control_outcomes'])])
    fig,ax=plt.subplots(figsize=(9,5))
    ax.imshow(matrix,vmin=0,vmax=3,cmap='YlGnBu')
    for i,o in enumerate(origins):
        selected=result['summary']['origins'][str(o)]['native_selected']
        for j,n in enumerate(matrix[i]):
            ax.text(j,i,f'{n}/3'+(' *' if j<3 and [195,196,197][j]==selected else ''),
                    ha='center',va='center',fontsize=16,color='white' if n>=2 else '#172b4d')
    ax.set_xticks(range(4),['Plan195\nfull32','Plan196\nfull32','Plan197\nfull32','Plan195 control\nfeedback16'])
    ax.set_yticks(range(4),[f'Start{o}' for o in origins])
    ax.set_title('Completed-task successes on each fixed start\nThree continuation streams per cell; * highest native value',pad=15)
    fig.text(.5,.02,'Four inspected development starts. Counts are not population success probabilities.',ha='center',fontsize=9)
    fig.tight_layout(rect=[0,.04,1,1]);path=output/'plan-outcomes.png';fig.savefig(path,dpi=160);plt.close(fig)
    figures=[{'path':str(path.relative_to(ROOT)),'sha256':sha256_file(path)}]

    # This case was selected after observing its mixed task outcomes; it is explanatory, not a new test.
    fig,axes=plt.subplots(3,1,figsize=(10,9),sharex=True)
    colors=['#0072b2','#d55e00','#009e73'];details=[]
    for stream,color in zip([195,196,197],colors):
        row=next(r for r in result['branches'] if r['origin']==210 and r['arm']=='full32' and r['candidate_seed']==195 and r['continuation_seed']==stream)
        task=lines(source/'artifacts'/row['sim_job']/'task-trace.jsonl')
        x=np.array([t['episode_action_index'] for t in task]);height=(np.array([t['object_position'][2] for t in task])-task[0]['object_position'][2])*100
        xy=np.array([t['target_xy_distance'] for t in task])*100;hand=np.array([t['gripper_object_distance'] for t in task])*100
        label=f'Stream{stream}: '+('success' if row['success'] else 'no success by600')
        for ax,y in zip(axes,[height,xy,hand]):ax.plot(x,y,label=label,color=color,linewidth=1.7)
        inside=[t for t in task if t['target_xy_distance']<.04 and t['target_abs_z_distance']<.10]
        details.append({'stream':stream,'success':row['success'],'first_placement_pose':inside[0]['episode_action_index'] if inside else None,
                        'last_placement_pose':inside[-1]['episode_action_index'] if inside else None,
                        'max_hand_distance_while_placed_cm':max(t['gripper_object_distance'] for t in inside)*100 if inside else None})
    for ax in axes:
        ax.axvline(128,color='#555555',linestyle=':',label='Matched forecast endpoint128' if ax is axes[0] else None)
        ax.set_xlim(96,320);ax.grid(alpha=.2)
    axes[0].set_ylabel('Mug height above start (cm)');axes[0].legend(fontsize=8,loc='upper left')
    axes[1].set_ylabel('Mug to target, XY (cm)');axes[1].axhline(4,color='#555555',linestyle='--');axes[1].set_ylim(bottom=0)
    axes[2].set_ylabel('Hand to mug (cm)');axes[2].axhline(25,color='#555555',linestyle='--');axes[2].set_ylim(bottom=0)
    axes[2].set_xlabel('Total executed task commands (20 Hz)')
    fig.suptitle('Same grasp plan and same actual128 endpoint; different later outcomes\nStart210, plan195. Post-outcome diagnostic; failures continue to600.')
    fig.text(.5,.02,'Native success requires XY <4cm, |Z error| <10cm and hand distance >25cm together. No added stability rule.',ha='center',fontsize=9)
    fig.tight_layout(rect=[0,.04,1,.94]);path=output/'origin210-placement-traces.png';fig.savefig(path,dpi=160);plt.close(fig)
    figures.append({'path':str(path.relative_to(ROOT)),'sha256':sha256_file(path)})
    publish(output/'post-outcome-figures.json',{'figures':figures,'origin210_diagnostics':details,
        'case_selected_after_outcomes':True,'prediction_or_judgments_changed':False,'new_rollouts':0})
    print(json.dumps({'figures':figures,'origin210':details},indent=2))


if __name__=='__main__':main()
