"""Read-only final audit of the completed pilot and its actual contact traces."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'scripts'))
from wmd.assets import sha256_file
from wmd.observation_bundle import IMAGES,read_bundle
from wmd.candidate_bundle import read_candidate
from wmd.pilot_exchange import publish
from analyze_contact_decisions import analyze


def read(path):return json.loads(path.read_text())


def finalize(base,figures):
    local_job=ROOT/'outputs/jobs/contact-follow-20261108-02/result.json'
    assert read(local_job)['state']=='succeeded'
    assert read(base/'result.json')['status']=='completed_collection_and_analysis'
    terminal=read(base/'remote-terminal.json')
    assert terminal['coordinator']['state']=='succeeded' and terminal['run']['status']=='completed'
    assert not terminal['run'].get('cleanup_errors')
    runs=[base/'mirror'/f'origin{s}' for s in [206,207,208,209]]
    measured=json.loads(json.dumps(analyze(runs),allow_nan=False))
    assert measured==read(base/'analysis.json'), 'Recomputed command/image analysis differs'
    assert measured['known_branches']==36 and measured['unknown_or_unavailable']==0
    summary={'scope':'post-hoc completed fixed-pilot audit; no new collection or numerical visual judgments',
             'checked_at_utc':datetime.now(timezone.utc).isoformat(),
             'coordinator_result':terminal['coordinator'],'local_follower_result':read(local_job),
             'branches':36,'originating_states':4,'successful':measured['successful'],
             'failed_at_original_horizon':measured['failed_at_horizon'],
             'invalid_or_unknown':0,'matched_nominal32_futures':0,'origins':{},
             'observed_within_origin_success_selection_headroom':False,
             'numerical_human_or_automated_visual_scores':False,
             'new_model_simulator_or_gpu_jobs':False,'source_files':{}}
    frame_rows=[]
    curves=[]
    import numpy as np
    for run in runs:
        result=read(run/'result.json')
        identity,record=next(iter(result['origins'].items()))
        observed=measured['origins'][f'origin{identity}']
        task_rows=[]
        for branch in result['branches']:
            task_file=run/'artifacts'/branch['sim_job']/'task-trace.jsonl'
            task=[json.loads(line) for line in task_file.read_text().splitlines()]
            assert len(task)==branch['actions']
            assert [t['episode_action_index'] for t in task]==list(range(1,len(task)+1))
            contacts=[t['episode_action_index'] for t in task if t['stop_contact']]
            offs=[t['episode_action_index'] for t in task if not t['microwave_on']]
            closest=min(task,key=lambda t:t['gripper_stop_button_distance'])
            task_rows.append({'candidate_seed':branch['candidate_seed'],'continuation_seed':branch['continuation_seed'],
                'success':branch['success'],'actions':branch['actions'],
                'first_stop_contact_action':contacts[0] if contacts else None,
                'last_stop_contact_action':contacts[-1] if contacts else None,
                'first_microwave_off_action':offs[0] if offs else None,
                'microwave_on_at_240':task[239]['microwave_on'],
                'microwave_on_at_272':task[271]['microwave_on'],
                'microwave_on_final':task[-1]['microwave_on'],
                'distance_at240_m':task[239]['gripper_stop_button_distance'],
                'distance_at272_m':task[271]['gripper_stop_button_distance'],
                'minimum_gripper_reference_distance_m':closest['gripper_stop_button_distance'],
                'minimum_distance_action':closest['episode_action_index'],
                'door_ever_open':any(t['door_open'] for t in task),
                'start_button_ever_contacted':any(t['start_contact'] for t in task),
                'task_trace_sha256':sha256_file(task_file)})
            if branch['candidate_seed']==195 and branch['continuation_seed']==195:
                curves.append((int(identity),task,branch['success']))
        assert all(r['microwave_on_at_240'] and not r['door_ever_open'] and not r['start_button_ever_contacted'] for r in task_rows)
        if observed['successful']==9:
            assert all(r['first_stop_contact_action']==r['first_microwave_off_action'] and
                       not r['microwave_on_final'] for r in task_rows)
        if observed['failed_at_original_horizon']==9:
            assert all(r['first_stop_contact_action'] is None and r['microwave_on_final'] and
                       r['distance_at272_m']>r['distance_at240_m'] for r in task_rows)
        summary['matched_nominal32_futures']+=observed['nominal32_images']
        summary['origins'][identity]={'candidate_outcomes':observed['candidate_outcomes'],
            'successful':observed['successful'],'failed_at_horizon':observed['failed_at_original_horizon'],
            'candidate_means':observed['candidate_means'],'native_values':observed['native_values'],
            'native_mean':observed['native_mean'],'uniform_mean':observed['uniform_mean'],
            'first_mean':observed['first_mean'],'leave_one_seed_out_mean':observed['leave_one_seed_out_mean'],
            'native_selection_changed_on_reconstructed_input':observed['sensitivity']['selection_changed'],
            'actual_candidate_commands_checked':observed['actual_candidate_commands_checked'],'task_traces':task_rows}
        summary['source_files'][run.name]={f:sha256_file(run/f) for f in ['run.json','result.json','audit.json']}
        current,manifest=read_bundle(run/'observations'/record['anchor']['observation'])
        candidate=record['proposals']['195']
        predicted,_=read_candidate(run/'candidates'/candidate['candidate'],manifest['digest'])
        branch=next(b for b in result['branches'] if b['candidate_seed']==195 and b['continuation_seed']==195)
        actual,_=read_bundle(run/'observations'/branch['nominal_receipt']['observation'])
        frame_rows.append((int(identity),observed['successful'],[np.flipud(current[IMAGES[2]]),predicted['future_wrist_image'],np.flipud(actual[IMAGES[2]])]))
    assert summary['matched_nominal32_futures']==36
    summary['model_queries_including_reused_prefix']=len(terminal['run']['model_calls'])
    summary['actual_model_commands_checked']=sum(r['actual_candidate_commands_checked'] for r in summary['origins'].values())
    summary['frozen_prefix_replay_commands_checked']=240*36
    summary['source_files']['analysis.json']=sha256_file(base/'analysis.json')
    summary['source_files']['remote-terminal.json']=sha256_file(base/'remote-terminal.json')
    summary['source_files']['finalize.py']=sha256_file(Path(__file__))
    figures.mkdir(parents=True,exist_ok=False)
    from PIL import Image,ImageDraw
    canvas=Image.new('RGB',(1368,4*484+48),'white');draw=ImageDraw.Draw(canvas)
    for j,title in enumerate(['Current: action240','Predicted nominal32','Actual: action272']):draw.text((j*456+12,12),title,fill='black')
    for i,(origin,success,frames) in enumerate(frame_rows):
        for j,frame in enumerate(frames):canvas.paste(Image.fromarray(frame).resize((448,448)),(j*456+4,i*484+68))
        draw.text((12,i*484+46),f'Start {origin}: {success}/9 successful runs; representative candidate195 / continuation195',fill='black')
    canvas.save(figures/'four-start-wrist-comparison.png')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(11,7),sharex=True,sharey=True)
    for ax,(origin,task,success) in zip(axes.flat,curves):
        subset=[r for r in task if 160<=r['episode_action_index']<=320]
        ax.plot([r['episode_action_index'] for r in subset],[100*r['gripper_stop_button_distance'] for r in subset],color='#176b88',lw=2)
        ax.axvline(240,color='#222222',ls='--',label='Decision at240')
        ax.axvline(272,color='#8f8f8f',ls=':',label='Actual future at272')
        contact=[r for r in subset if r['stop_contact']]
        if contact:
            ax.scatter([r['episode_action_index'] for r in contact],[100*r['gripper_stop_button_distance'] for r in contact],s=12,color='#c04530',zorder=4,label='Recorded stop contact')
        ax.set_title(f'Start {origin}: '+('success' if success else 'no success by500'))
        ax.set_ylim(0,65);ax.grid(alpha=.2)
    axes[0,0].legend(fontsize=8)
    fig.supxlabel('Executed episode action index');fig.supylabel('Gripper reference point to stop-button geometry (cm)')
    fig.suptitle('One fixed candidate/continuation per start; contact labels are simulator diagnostics')
    fig.tight_layout(rect=[.02,.02,1,.95]);fig.savefig(figures/'recorded-approach-and-contact.png',dpi=160);plt.close(fig)
    summary['illustrations']={p.name:{'path':str(p),'sha256':sha256_file(p)} for p in figures.glob('*.png')}
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--followup',type=Path,default=ROOT/'outputs/contact_followup_2026-11-08/contact-02')
    p.add_argument('--figures',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    report=finalize(a.followup,a.figures)
    publish(a.output,report)
    print(json.dumps({k:report[k] for k in ['branches','successful','failed_at_original_horizon','matched_nominal32_futures','actual_model_commands_checked','model_queries_including_reused_prefix']}))


if __name__=='__main__':main()
