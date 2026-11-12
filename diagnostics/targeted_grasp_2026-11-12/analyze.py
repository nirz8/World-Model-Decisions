"""Independent local frame/command/path inspection of completed private evidence."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.spatial.transform import Rotation
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.targeted_grasp import geometry_targets
BASE=ROOT/'outputs/targeted_grasp_2026-11-12/mirror'
ORIGINS=(218,219,220,221);PLANS=('base_hold','body_target','handle_target')
LABELS={'base_hold':'Original + hold','body_target':'Rim target','handle_target':'Handle target'}
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def arrays(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}

def run(write=True):
    audit=read(BASE/'audit.json');assert audit['status']=='completed' and audit['valid_completed_slots']==24
    rows=[];paths={};pairs=[];first={};geometry_checks=0;world_checks=0;command_checks=0
    maximum_geometry_error=0.;maximum_command_error=0.;maximum_world_error=0.
    inspection=BASE/'inspection';inspection.mkdir(exist_ok=not write)
    for row in audit['episodes']:
        o,p,k=row['origin'],row['plan'],row['repeat'];folder=BASE/'artifacts'/row['job']
        ep=read(folder/'episode.json');ss=lines(folder/'steps.jsonl');tt=lines(folder/'task-trace.jsonl')
        actual=arrays(folder/'commands.npz')['actions'];np.testing.assert_array_equal(actual,[x['actual_action'][:7] for x in ss[96:]])
        assert len(tt)==193 and row['calibration_complete']
        if p!='base_hold':
            recomputed=geometry_targets(arrays(folder/'geometry.npz')['vertices']);saved=ep['local_geometry_targets']
            for name in saved:
                error=float(np.max(np.abs(np.asarray(recomputed[name])-saved[name])))
                maximum_geometry_error=max(maximum_geometry_error,error)
                np.testing.assert_allclose(recomputed[name],saved[name],atol=1e-8,rtol=0)
            geometry_checks+=1
            frozen=ep['frozen_geometry_target'];pose=tt[108]
            np.testing.assert_array_equal(frozen['mug_position'],pose['object_position'])
            np.testing.assert_array_equal(frozen['mug_rotation'],pose['object_rotation'])
            np.testing.assert_array_equal(frozen['eef_rotation_at_freeze'],pose['eef_site_rotation'])
            obj_r=np.array(frozen['mug_rotation']);obj_p=np.array(frozen['mug_position'])
            local=np.array(saved['body_point' if p=='body_target' else 'handle_point'])
            point=obj_p+obj_r@local
            jaw=obj_r@np.array(saved['body_jaw_axis_local' if p=='body_target' else 'handle_jaw_axis_local']);jaw/=np.linalg.norm(jaw)
            down=-obj_r[:,2];down/=np.linalg.norm(down)
            lateral=np.cross(down,jaw);lateral/=np.linalg.norm(lateral);jaw=np.cross(lateral,down)
            rotations=[np.column_stack((jaw,lateral,down)),np.column_stack((-jaw,-lateral,down))]
            selected=min(rotations,key=lambda r:Rotation.from_matrix(r@np.array(frozen['eef_rotation_at_freeze']).T).magnitude())
            target=point-selected@np.array(ep['pad_geometry']['pad_offset_local'])
            for a,b in ((point,frozen['grasp_point_world']),(selected,frozen['eef_rotation_world']),(target,frozen['eef_target_world'])):
                maximum_world_error=max(maximum_world_error,float(np.max(np.abs(a-b))))
                np.testing.assert_allclose(a,b,atol=1e-12,rtol=0)
            world_checks+=1
            if k==0:
                for i,s in enumerate(ss[96:]):
                    current=tt[96+i];frame=np.array(s['command_origin_rotation'])
                    linear=frame.T@(np.array(s['target_world'])-current['eef_position'])/.05
                    angular=frame.T@Rotation.from_matrix(np.array(s['target_rotation_world'])@np.array(current['eef_site_rotation']).T).as_rotvec()/.5
                    expected=np.r_[np.clip(linear,-.8,.8),np.clip(angular,-.8,.8),-1. if i<52 else 1.]
                    error=float(np.max(np.abs(actual[i]-expected)));maximum_command_error=max(maximum_command_error,error)
                    np.testing.assert_allclose(actual[i],expected,atol=1e-12,rtol=0);command_checks+=1
        paths[o,p,k]=tt
        if k:
            old=paths[o,p,0];diffs={}
            for name in ('eef_position','object_position','eef_site_rotation','object_rotation','gripper_qpos'):
                a=np.asarray([x[name] for x in old],dtype=np.float64);b=np.asarray([x[name] for x in tt],dtype=np.float64)
                assert a.tobytes()==b.tobytes();diffs[name]=float(np.max(np.abs(a-b)))
            assert all(a['both_finger_contact_proxy']==b['both_finger_contact_proxy'] and a['counter_contact']==b['counter_contact'] for a,b in zip(old,tt))
            pairs.append({'origin':o,'plan':p,'full_path_byte_exact':True,'maximum_differences':diffs})
        else:
            first[o,p]=row
            geometry={}
            for name,index in [('decision',96),('target_frozen',108),('preclose',148),('closed',164),('lifted',184),('held',192)]:
                t=tt[index];hand=np.array(t['eef_position']);obj=np.array(t['object_position']);site_r=np.array(t['eef_site_rotation'])
                pad=hand+site_r@np.array(ep['pad_geometry']['pad_offset_local'])
                geometry[name]={'eef_minus_mug_body_center_world_m':(hand-obj).tolist(),
                                'pad_midpoint_in_mug_frame_m':(np.array(t['object_rotation']).T@(pad-obj)).tolist(),
                                'both_finger_contact_proxy':t['both_finger_contact_proxy'],'counter_contact':t['counter_contact'],
                                'mug_lift_from96_m':float(obj[2]-tt[96]['object_position'][2])}
            rows.append({'origin':o,'plan':p,'grasp_diagnostic':row['grasp_diagnostic'],'pose_diagnostics':row['pose_diagnostics'],
                         'private_geometry_diagnostic':geometry,'native_success_observed':row['native_success_observed']})
    colors=('#777777','#b36732','#307ca2');fig,axes=plt.subplots(2,2,figsize=(11,8))
    for origin,ax in zip(ORIGINS,axes.flat):
        for p,c in zip(PLANS,colors):
            tt=paths[origin,p,0];lift=(np.array([x['object_position'][2] for x in tt[96:]])-tt[96]['object_position'][2])*1000
            d=first[origin,p]['grasp_diagnostic'];label=f'{LABELS[p]}: {d["last8_contact_count"]}/8 contacts, {lift[-1]:.1f}mm'
            ax.plot(np.arange(len(lift))/20,lift,color=c,label=label)
        ax.axhline(20,color='#aaa',ls='--',lw=.8);ax.set(title=f'Saved start {origin}',xlabel='Seconds after step96',ylabel='Mug lift (mm)')
        ax.legend(fontsize=8);ax.grid(alpha=.15)
    fig.suptitle('Explicit mug targeting: measured short grasp outcomes',fontsize=14)
    fig.text(.5,.012,'Four development starts; 24 runs = 12 command sequences plus exact replays. Privileged geometry; full-task success unmeasured.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.04,1,.95));fig.savefig(BASE/'comparison.png',dpi=160);plt.close(fig)
    for origin in ORIGINS:
        views=[('96','robot0_eye_in_hand_image','Start96 wrist'),('148','robot0_eye_in_hand_image','Pre-close148 wrist'),
               ('164','robot0_eye_in_hand_image','Closed164 wrist'),('184','robot0_eye_in_hand_image','Lifted184 wrist'),
               ('192','robot0_eye_in_hand_image','Final192 wrist'),('192','robot0_agentview_left_image','Final left'),
               ('192','robot0_agentview_right_image','Final right')]
        canvas=Image.new('RGB',(224*len(views),68+3*250),'white');draw=ImageDraw.Draw(canvas)
        draw.text((6,5),f'{origin}: actual simulator frames, upright once. Privileged geometry grasp diagnostic; native full-task outcome unmeasured.',fill='black')
        for j,(_,_,label) in enumerate(views):draw.text((224*j+4,35),label,fill='black')
        for i,p in enumerate(PLANS):
            row=first[origin,p];folder=BASE/'artifacts'/row['job'];ep=read(folder/'episode.json');d=row['grasp_diagnostic'];y=68+i*250
            draw.text((6,y),f'{LABELS[p]}; contact {d["last8_contact_count"]}/8, lift {1000*d["mug_height_delta_from96_m"]:.1f}mm, counter {d["last8_counter_contact_count"]}/8; screen {d["held_lift_proxy"]}',fill='black')
            for j,(count,camera,_) in enumerate(views):
                a=arrays(folder/ep['observations'][count]['folder']/'observation.npz')[camera]
                canvas.paste(Image.fromarray(np.flipud(a)),(224*j,y+24))
        canvas.save(inspection/f'e{origin}.png')
    final_canvas=Image.new('RGB',(4*224,34+24*244),'white');draw=ImageDraw.Draw(final_canvas)
    for i,row in enumerate(audit['episodes']):
        folder=BASE/'artifacts'/row['job'];ep=read(folder/'episode.json');obs=arrays(folder/ep['observations']['192']['folder']/'observation.npz');y=34+i*244
        draw.text((4,y),row['job'],fill='black')
        for j,camera in enumerate(('robot0_eye_in_hand_image','robot0_agentview_left_image','robot0_agentview_right_image')):
            final_canvas.paste(Image.fromarray(np.flipud(obs[camera])),(224*j,y+20))
    final_canvas.save(inspection/'all24-endpoints.png')
    result={'status':'completed','source_commit':audit['source_commit'],'cases':rows,'repeated_paths':pairs,
        'local_geometry_recomputations':geometry_checks,'world_pose_recomputations':world_checks,'feedback_commands_recomputed':command_checks,
        'maximum_geometry_recompute_error':maximum_geometry_error,'maximum_world_pose_recompute_error':maximum_world_error,
        'maximum_feedback_command_recompute_error':maximum_command_error,'routes':audit['routes'],
        'native_full_task_utility':None,'prediction_improvement_effect':None,
        'scope':'Posthoc geometry/frame/command validation and short grasp feasibility only; exact replays are not independent stochastic evidence.'}
    if write:
        with (BASE/'analysis.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('cases','repeated_paths')}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--render-only',action='store_true');a=p.parse_args();run(write=not a.render_only)
