"""Private posthoc path and picture inspection; no new success definition."""
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'outputs/recovery_calibration_2026-11-12/mirror'
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def arrays(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}


def run(write_analysis=True):
    audit=read(BASE/'audit.json');assert audit['status']=='completed' and audit['valid_completed_slots']==23
    first={};paths={};rows=[];repeat_paths=[];inspection=BASE/'inspection';inspection.mkdir(exist_ok=not write_analysis)
    for row in audit['episodes']:
        o,p,k=row['origin'],row['plan'],row['repeat'];folder=BASE/'artifacts'/row['job']
        ep=read(folder/'episode.json');ss=lines(folder/'steps.jsonl');tt=lines(folder/'task-trace.jsonl')
        actual=arrays(folder/'commands.npz')['actions'];np.testing.assert_array_equal(actual,[x['actual_action'][:7] for x in ss[96:]])
        if p!='base_hold' and k==0:
            anchor=np.array(ep['anchor_world']);initial=np.array(ep['robot_origin_rotation']);sign=-1 if p=='recover_minus' else 1
            for i,s in enumerate(ss[96:]):
                offset=np.array([0.,sign*.04 if 16<=i<28 else 0.,.04 if 4<=i<28 or i>=52 else 0.])
                current=np.array(tt[96+i]['eef_position']);rotation=np.array(s['command_origin_rotation'])
                expected=np.r_[np.clip(rotation.T@(anchor+initial@offset-current)/.05,-.8,.8),[0.,0.,0.,-1. if i<44 else 1.]]
                np.testing.assert_array_equal(actual[i],expected)
        key=o,p
        if key not in first:first[key]=row
        paths[o,p,k]=tt
        if k and not row['unpaired_due_preserved_setup_failure']:
            source=paths[o,p,0];assert len(source)==len(tt)
            for field in ('eef_position','object_position'):
                assert np.asarray([x[field] for x in source],dtype=np.float64).tobytes()==np.asarray([x[field] for x in tt],dtype=np.float64).tobytes()
            delta=max(np.linalg.norm(np.array(a['eef_position'])-b['eef_position']) for a,b in zip(source,tt))
            objects=max(np.linalg.norm(np.array(a['object_position'])-b['object_position']) for a,b in zip(source,tt))
            repeat_paths.append({'origin':o,'plan':p,'maximum_eef_path_difference_m':float(delta),'maximum_object_path_difference_m':float(objects)})
        if k==0 or row['unpaired_due_preserved_setup_failure']:
            geometry={}
            for phase,index in [('decision',96),('returned',140),('closed',148),('lifted',160)]:
                if len(tt)<=index:continue
                hand=np.array(tt[index]['eef_position']);obj=np.array(tt[index]['object_position'])
                geometry[phase]={'eef_minus_mug_body_center_world_m':(hand-obj).tolist(),
                                 'eef_to_mug_body_center_distance_m':float(np.linalg.norm(hand-obj)),
                                 'both_finger_contact_proxy':tt[index]['both_finger_contact_proxy']}
            rows.append({'origin':o,'plan':p,'representative_repeat':k,'motion':row['motion'],
                         'grasp_diagnostic':row['grasp_diagnostic'],'private_geometry_diagnostic':geometry})
    plans=('base_hold','recover_minus','recover_plus');colors=('#777777','#bd7044','#457eac')
    fig,axes=plt.subplots(2,2,figsize=(11,8))
    for origin,ax in zip((218,219,220,221),axes.flat):
        for p,color in zip(plans,colors):
            row=first[origin,p];ep=read(BASE/'artifacts'/row['job']/'episode.json');tt=paths[origin,p,row['repeat']]
            rotation=np.array(ep['robot_origin_rotation']);anchor=np.array(ep['anchor_world'])
            path=(np.array([x['eef_position'] for x in tt[96:]])-anchor)@rotation*100
            diagnostic=row['grasp_diagnostic']
            label=f'{p}: endpoint unavailable' if diagnostic is None else f'{p}: contact {diagnostic["last8_contact_count"]}/8, mug lift {1000*diagnostic["mug_height_delta_from96_m"]:.1f}mm'
            ax.plot(path[:,1],path[:,2],color=color,label=label)
            for index in (16,28,44,64):
                if len(path)>index:ax.scatter(path[index,1],path[index,2],s=18,color=color)
        ax.set(title=f'Saved start {origin}',xlabel='Lateral displacement (cm)',ylabel='Vertical displacement (cm)')
        ax.axhline(0,color='#dddddd',lw=.7);ax.axvline(0,color='#dddddd',lw=.7);ax.legend(fontsize=7)
    fig.suptitle('Actual hand paths: short recovery calibration',fontsize=14)
    fig.text(.5,.01,'Four development starts; 23 completed slots + 1 preserved setup failure. Mug lift is relative to step96; full-task success is unmeasured.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.04,1,.95));fig.savefig(BASE/'comparison.png',dpi=160);plt.close(fig)
    for origin in (218,219,220,221):
        canvas=Image.new('RGB',(1120,68+3*250),'white');draw=ImageDraw.Draw(canvas)
        draw.text((6,5),f'{origin}: representative raw upright views; calibration only; no model judgments',fill='black')
        for j,label in enumerate(('Decision96 wrist','At140 wrist','At148 wrist','Calib end wrist','Calib end left view')):draw.text((j*224+3,35),label,fill='black')
        for i,p in enumerate(plans):
            row=first[origin,p];folder=BASE/'artifacts'/row['job'];ep=read(folder/'episode.json');y=68+i*250
            diagnostic=row['grasp_diagnostic']
            label='nominal endpoint unavailable' if diagnostic is None else f'20mm screen={diagnostic["held_lift_proxy"]}, contacts={diagnostic["last8_contact_count"]}/8, mug lift={1000*diagnostic["mug_height_delta_from96_m"]:.1f}mm'
            draw.text((6,y),f'{p}; representative repeat{row["repeat"]}; {label}',fill='black')
            final=str(ep['actions_executed'])
            for j,(count,camera) in enumerate([('96','robot0_eye_in_hand_image'),('140','robot0_eye_in_hand_image'),('148','robot0_eye_in_hand_image'),(final,'robot0_eye_in_hand_image'),(final,'robot0_agentview_left_image')]):
                if count not in ep['observations']:continue
                a=arrays(folder/ep['observations'][count]['folder']/'observation.npz')[camera]
                canvas.paste(Image.fromarray(np.flipud(a)),(224*j,y+24))
        canvas.save(inspection/f'e{origin}.png')
    result={'audit':audit,'representative_cases':rows,'repeated_paths':repeat_paths,
            'native_full_task_utility':None,'prediction_improvement_effect':None,
            'scope':'Posthoc engineering and grasp feasibility; no full-task or prediction comparison was executed.'}
    if write_analysis:
        with (BASE/'analysis.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'representative_cases':len(rows),'replayed_paths':len(repeat_paths),'summary':audit['routes']}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--render-only',action='store_true');a=p.parse_args()
    run(write_analysis=not a.render_only)
