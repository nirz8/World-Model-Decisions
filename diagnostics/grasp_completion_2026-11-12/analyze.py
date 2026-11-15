"""Posthoc native completion table, factual motion diagnostics and actual pictures."""
import argparse,json,math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'outputs/grasp_completion_2026-11-12/mirror';RUN=BASE/'full-01'
ORIGINS=(218,219,220,221);PLANS=('original','base_hold','body_target','handle_target')
LABELS={'original':'Ordinary original','base_hold':'Original + hold','body_target':'Rim target','handle_target':'Handle target'}
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def arrays(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}

def main(write=True):
    audit=read(BASE/'audit.json');r=read(RUN/'result.json');assert audit['status']==r['status']=='completed'
    rows=[];paths={};pictures=[];commands_recomputed=0;native_frames_recomputed=0;maximum_distance_error=0.
    for old in (False,True):
        for row in r['baseline'] if old else r['branches']:
            plan='original' if old else row['plan'];job=row['sim_job'];o=row['origin'];k=row['repeat']
            folder=BASE/('cached-artifacts' if old else 'artifacts')/job;ep=read(folder/'episode.json');tt=lines(folder/'task-trace.jsonl');ss=lines(folder/'steps.jsonl')
            assert len(ss)==ep['actions_executed'] and len(tt)==len(ss)+1 and ep['success']==row['success']
            if not old:
                # A second decoder independently checks all explicit macro command arrays.
                with np.load(RUN/'input/recorded'/f'e{o}-{plan}'/'commands.npz',allow_pickle=False) as z:commands=z['actions']
                np.testing.assert_array_equal(commands[:min(len(ss)-96,96)],[x['actual_action'][:7] for x in ss[96:192]])
                prefix=read(RUN/'input/prefixes'/f'origin{o}.json');np.testing.assert_array_equal(prefix['actions'],[x['actual_action'][:7] for x in ss[:96]])
            offset=min(96 if old else 192,len(ss))
            candidate_root=BASE/'cached-source/candidates' if old else RUN/'candidates'
            for chunk in ep['chunks']:
                data=arrays(candidate_root/chunk['candidate']/'candidate.npz')['actions'];n=chunk['steps_executed']
                np.testing.assert_array_equal(data[:n],[z['actual_action'][:7] for z in ss[offset:offset+n]])
                offset+=n
            assert offset==len(ss)
            commands_recomputed+=len(ss)
            obj=np.array([z['object_position'] for z in tt]);target=np.array([z['target_site_position'] for z in tt]);hand=np.array([z['gripper_site_position'] for z in tt])
            xy=np.linalg.norm(obj[:,:2]-target[:,:2],axis=1);dz=np.abs(obj[:,2]-target[:,2]);distance=np.linalg.norm(obj-hand,axis=1)
            for key,value in [('target_xy_distance',xy),('target_abs_z_distance',dz),('gripper_object_distance',distance)]:
                logged=np.array([z[key] for z in tt]);maximum_distance_error=max(maximum_distance_error,float(np.max(np.abs(value-logged))))
                np.testing.assert_allclose(value,logged,atol=1e-12,rtol=0)
            native=(xy<.04)&(dz<.10)&(distance>.25);np.testing.assert_array_equal(native,[z['native_success'] for z in tt])
            assert bool(native[-1])==row['success'] and not np.any(native[:-1]);native_frames_recomputed+=len(tt)
            handoff=128 if old else 192;active=tt[min(handoff,len(tt)-1):];placed=lambda x:x['target_xy_distance']<.04 and x['target_abs_z_distance']<.10
            first=lambda f:next((x['episode_action_index'] for x in active if f(x)),None)
            quat=np.array(tt[-1]['object_quaternion_wxyz']);quat/=np.linalg.norm(quat)
            tilt=math.degrees(math.acos(float(np.clip(1-2*(quat[1]**2+quat[2]**2),-1,1))))
            diag={'handoff':handoff,'handoff_both_finger_contact':tt[handoff]['both_finger_contact_proxy'] if len(tt)>handoff else None,
                  'handoff_mug_height_delta_from96_m':float(tt[handoff]['object_position'][2]-tt[96]['object_position'][2]) if len(tt)>handoff else None,
                  'handoff_last8_both_finger_contacts':sum(z['both_finger_contact_proxy'] for z in tt[handoff-7:handoff+1]) if len(tt)>handoff else None,
                  'handoff_counter_contact':tt[handoff]['counter_contact'] if len(tt)>handoff else None,
                  'first_no_both_finger_contact_after_handoff':first(lambda x:not x['both_finger_contact_proxy']),
                  'first_entered_native_placement_region':first(placed),'first_coffee_machine_contact':first(lambda x:x['coffee_machine_contact']),
                  'minimum_target_xy_distance_m':min(x['target_xy_distance'] for x in active),
                  'minimum_target_abs_z_distance_m':min(x['target_abs_z_distance'] for x in active),
                  'final_in_native_placement_region':placed(tt[-1]),'final_gripper_withdrawn_gt25cm':tt[-1]['gripper_object_distance']>.25,
                  'final_tilt_degrees_quality_only':tilt,'final_task_facts':tt[-1]}
            rows.append({'origin':o,'plan':plan,'repeat':k,'continuation_seed':row['continuation_seed'],'cached':old,'source_job':job,
                         'success':row['success'],'actions':len(ss),'diagnostic':diag})
            paths[o,plan,k]=tt
            final=ep['chunks'][-1]['observation'] if ep['chunks'] else ep['handoff']['observation']
            obs=BASE/'cached-source/observations'/final if old else RUN/'observations'/final
            pictures.append((o,plan,k,obs,diag,row['success']))
    assert len(rows)==48 and len(paths)==48
    inspection=BASE/'inspection';inspection.mkdir(exist_ok=not write)
    fig,axes=plt.subplots(1,2,figsize=(11,4.5),gridspec_kw={'width_ratios':[1.3,1]})
    matrix=np.array([[sum(x['success'] for x in rows if x['origin']==o and x['plan']==p) for p in PLANS] for o in ORIGINS])
    ax=axes[0];ax.imshow(matrix,vmin=0,vmax=3,cmap='YlGn',aspect='auto')
    ax.set_xticks(range(4),[LABELS[p] for p in PLANS],rotation=20,ha='right');ax.set_yticks(range(4),[str(x) for x in ORIGINS]);ax.set(ylabel='Saved development start',title='Native full-task completions')
    for i in range(4):
        for j in range(4):ax.text(j,i,f'{matrix[i,j]}/3',ha='center',va='center',fontsize=13,color='white' if matrix[i,j]>=2 else 'black')
    totals=matrix.sum(axis=0);axes[1].bar(range(4),totals,color=['#888888','#bbbbbb','#b36732','#307ca2'])
    axes[1].set_xticks(range(4),[LABELS[p] for p in PLANS],rotation=20,ha='right');axes[1].set(ylim=(0,12.8),ylabel='Completed trials of 12',title='Totals over four starts')
    for j,n in enumerate(totals):axes[1].text(j,n+.15,f'{n}/12',ha='center')
    fig.suptitle('Rim/handle grasp + unchanged policy continuation',fontsize=14)
    fig.text(.5,.02,'36 new trials + 12 cached ordinary originals. Three streams share each start; privileged grasp recipes; native 600-action limit unchanged.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.06,1,.92));fig.savefig(BASE/'comparison.png',dpi=160);plt.close(fig)
    for origin in ORIGINS:
        canvas=Image.new('RGB',(3*3*224,50+4*250),'white');draw=ImageDraw.Draw(canvas)
        draw.text((5,5),f'{origin}: actual terminal wrist/left/right views for all three continuation streams; task truth from native telemetry.',fill='black')
        for i,p in enumerate(PLANS):
            for k in (0,1,2):
                item=next(x for x in pictures if x[:3]==(origin,p,k));obs=arrays(item[3]/'observation.npz');y=50+i*250;x=k*3*224
                draw.text((x+3,y),f'{LABELS[p]}, stream{195+k}: success={item[-1]}',fill='black')
                for j,c in enumerate(('robot0_eye_in_hand_image','robot0_agentview_left_image','robot0_agentview_right_image')):
                    canvas.paste(Image.fromarray(np.flipud(obs[c])),(x+224*j,y+24))
        canvas.save(inspection/f'e{origin}-all-final.png')
    # Fixed phase snapshots permit checking what happened after a rescued grasp.
    for origin in ORIGINS:
        canvas=Image.new('RGB',(6*224,60+3*250),'white');draw=ImageDraw.Draw(canvas)
        draw.text((4,4),f'{origin}: repeat0 actual continuation; final views use the true stopping boundary.',fill='black')
        for i,p in enumerate(PLANS[1:]):
            row=next(x for x in rows if x['origin']==origin and x['plan']==p and x['repeat']==0);ep=read(BASE/'artifacts'/row['source_job']/'episode.json');y=60+i*250
            draw.text((4,y),f'{LABELS[p]}: native success={row["success"]}, actions={row["actions"]}',fill='black')
            choices=[(192,'robot0_eye_in_hand_image'),(256,'robot0_eye_in_hand_image'),(320,'robot0_eye_in_hand_image'),(384,'robot0_eye_in_hand_image'),(row['actions'],'robot0_agentview_left_image'),(row['actions'],'robot0_agentview_right_image')]
            receipts=[ep['handoff'],*ep['chunks']];lookup={int(read(RUN/'observations'/q['observation']/'manifest.json')['provenance']['boundary'][5:]):q for q in receipts}
            for j,(count,c) in enumerate(choices):
                if count not in lookup:continue
                q=lookup[count];obs=arrays(RUN/'observations'/q['observation']/'observation.npz');draw.text((224*j+4,y+12),str(count),fill='black');canvas.paste(Image.fromarray(np.flipud(obs[c])),(224*j,y+24))
        canvas.save(inspection/f'e{origin}-continuation.png')
    means=audit['summary']['origins']
    bank_best=sum(max(v['means'].values()) for v in means.values())/4
    informative=[int(o) for o,v in means.items() if len(set(v['means'].values()))>1]
    result={'status':'completed','source_commit':audit['source_commit'],'rows':rows,'summary':audit['summary'],
            'observed_bank_best_mean':bank_best,'utility_informative_origins':informative,
            'all_source_commands_recomputed':commands_recomputed,'native_frames_from_positions_recomputed':native_frames_recomputed,
            'maximum_task_distance_recompute_error':maximum_distance_error,
            'new_script_arrays_recomputed':36,'all48_final_views_prepared':True,
            'prediction_improvement_effect':None,'scope':'Native completion effect of supplied privileged grasps; descriptive diagnostics keep native utility unchanged.'}
    if write:
        with (BASE/'analysis.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'summary':audit['summary'],'new_trial_arrays_recomputed':36,'actual_final_cases':len(pictures)}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--render-only',action='store_true');args=p.parse_args();main(write=not args.render_only)
