"""Unlock exploratory outcomes only after the public-picture judgments are fixed."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_plan_evidence import audit_arrays,image_delta,lines,read
from wmd.coffee_plan_review import analyze,validate_public
from wmd.coffee_plans import CANDIDATES,ORIGINS
from wmd.pilot_exchange import publish


def main():
    import numpy as np
    from PIL import Image,ImageDraw
    from wmd.candidate_bundle import read_candidate
    from wmd.observation_bundle import read_bundle
    run_id='grasp-01';source=ROOT/'outputs/coffee_plan_followup_2026-11-09'/run_id
    if read(source/'result.json')['status']!='completed_audit_and_analysis':
        raise ValueError('Completed collection, transfer and independent audit required')
    review=source/'geometry-review';public=read(review/'public-pack.json');validate_public(public,review)
    judgment_path=review/'assistant-judgments.json'
    judgments=read(judgment_path)
    # This is deliberately the first outcome-unlocking operation in this finalizer.
    visual=analyze(source/'mirror',run_id,review,judgments)
    arrays=audit_arrays(source/'mirror',run_id)
    if arrays!=read(source/'analysis.json'):raise ValueError('Saved array analysis no longer recomputes')
    mirror=source/'mirror';run=mirror/run_id;result=read(run/'result.json')
    interim=ROOT/'outputs/coffee_plan_interim_2026-11-09'
    unlock=read(interim/'outcomes-first-unlock.json')
    for fixed in unlock['fixed_reviews']:
        path=interim/f'origin{fixed["origin"]}-geometry/assistant-judgments.json'
        if sha256_file(path)!=fixed['judgments_sha256']:raise ValueError('Pre-outcome judgment changed after first unlock')
    placement_dir=interim/'placement-analysis';inspection=read(placement_dir/'inspection.json')
    for item in inspection['figures']:
        if sha256_file(ROOT/item['path'])!=item['sha256']:raise ValueError('Inspected actual filmstrip changed')
        row=next(r for r in result['branches'] if r['origin']==210 and r['arm']=='full32' and r['candidate_seed']==195 and r['continuation_seed']==item['continuation_seed'])
        for name in ['episode.json','steps.jsonl','task-trace.jsonl']:
            if sha256_file(placement_dir/'data'/row['session']/name)!=sha256_file(mirror/'artifacts'/row['sim_job']/name):
                raise ValueError('Interim inspected trajectory differs from completed independent export')
        for obs in item['selected_boundaries']:
            _,manifest=read_bundle(run/'observations'/obs['observation'])
            if manifest['digest']!=obs['manifest_digest'] or sha256_file(run/'observations'/obs['observation']/'observation.npz')!=sha256_file(placement_dir/'data/observations'/obs['observation']/'observation.npz'):
                raise ValueError('Interim inspected actual image differs from completed export')
    output=ROOT/'outputs/coffee_plan_final_2026-11-09'/run_id;output.mkdir(parents=True,exist_ok=False)
    figures=[];diversity=[];endpoint_repeats=[];physical_traces=[];baseline_reproduction=[]
    old_mirror=ROOT/'outputs/coffee_followup_2026-11-09/coffee-01/mirror'
    old_result=read(old_mirror/'coffee-01/result.json')
    for row in result['branches']:
        base=mirror/'artifacts'/row['sim_job'];task=lines(base/'task-trace.jsonl')
        initial_z=task[0]['object_position'][2]
        placement=[t for t in task if t['target_xy_distance']<.04 and t['target_abs_z_distance']<.10]
        physical_traces.append({
            **{k:row[k] for k in ['origin','arm','candidate_seed','continuation_seed','repeat','success','actions']},
            'first_both_finger_contact':next((t['episode_action_index'] for t in task if t['both_finger_contact_proxy']),None),
            'both_finger_contact_commands':sum(t['both_finger_contact_proxy'] for t in task),
            'peak_height_above_initial_m':max(t['object_position'][2]-initial_z for t in task),
            'minimum_target_xy_distance_m':min(t['target_xy_distance'] for t in task),
            'first_placement_tolerance':next((t['episode_action_index'] for t in task if t['target_xy_distance']<.04 and t['target_abs_z_distance']<.10),None),
            'last_placement_tolerance':placement[-1]['episode_action_index'] if placement else None,
            'placement_tolerance_command_count':len(placement),
            'maximum_hand_distance_while_in_placement_tolerance_m':max(t['gripper_object_distance'] for t in placement) if placement else None,
            'terminal_private_task_state':task[-1],
            'scope':'post-outcome physical diagnostics; no changed utility or deployable inputs'})
        if row['arm']=='feedback16' and row['continuation_seed']==195:
            old=next(e for e in old_result['episodes'] if e['environment_seed']==row['origin'])
            original=old_mirror/'artifacts'/old['sim_job']
            old_steps,new_steps=lines(original/'steps.jsonl'),lines(base/'steps.jsonl')
            pairs=list(zip(old_steps,new_steps))
            first_difference=next((i for i,(a,b) in enumerate(pairs,1) if a['actual_action']!=b['actual_action']),None)
            old_episode,new_episode=read(original/'episode.json'),read(base/'episode.json')
            old_boundaries={c['total_actions']:c['observation'] for c in old_episode['chunks']}
            image_checks=[]
            for chunk in new_episode['chunks']:
                n=chunk['total_actions']
                if n in old_boundaries:
                    a,_=read_bundle(old_mirror/'coffee-01/observations'/old_boundaries[n])
                    b,_=read_bundle(run/'observations'/chunk['observation'])
                    image_checks.append({'boundary':n,'all_observation_arrays_exact':all(np.array_equal(a[k],b[k]) for k in a)})
            baseline_reproduction.append({'origin':row['origin'],'original_success':old['success'],'control_success':row['success'],
                'original_actions':len(old_steps),'control_actions':len(new_steps),'compared_commands':len(pairs),
                'first_different_actual_command':first_difference,
                'whole_actual_command_sequence_exact':first_difference is None and len(old_steps)==len(new_steps),
                'shared_legal_boundaries':image_checks,
                'scope':'original policy stream195 reproduction control; no replacement or tuning'})
    review_key=read(review/'private-key.json')['items']
    for o in ORIGINS:
        origin=result['origins'][str(o)];current,_=read_bundle(run/'observations'/origin['anchor_observation'])
        data={}
        figure=Image.new('RGB',(3*224,3*224+146),'white');draw=ImageDraw.Draw(figure)
        draw.text((8,6),f'Origin {o}: wrist views, current / predicted +32 / actual +32',fill='black')
        draw.text((8,23),'Disclosed-outcome analyst illustration. Same saved current observation.',fill='black')
        for column,c in enumerate(CANDIDATES):
            p=origin['proposals'][str(c)];data[c],_=read_candidate(run/'candidates'/p['candidate'],origin['anchor_manifest']['digest'])
            draw.text((column*224+6,43),f'Plan {c}',fill='black')
            pred_id=next(k for k,v in review_key.items() if v['origin']==o and v['candidate_seed']==c and v['source']=='predicted')
            with Image.open(review/(pred_id+'.png')) as card:
                figure.paste(card.crop((448,28,672,252)),(column*224,100))
                figure.paste(card.crop((448,284,672,508)),(column*224,324))
            row=next(r for r in result['branches'] if r['origin']==o and r['arm']=='full32' and r['candidate_seed']==c and r['repeat']==0)
            if row['nominal32_receipt']:
                actual_id=next(k for k,v in review_key.items() if v['origin']==o and v['candidate_seed']==c and v['source']=='actual')
                with Image.open(review/(actual_id+'.png')) as card:figure.paste(card.crop((448,284,672,508)),(column*224,548))
            else:draw.text((column*224+8,560),'Nominal actual unavailable',fill='black')
            summary=result['summary']['origins'][str(o)]
            means=summary.get('candidate_means',{});mean=means.get(str(c))
            draw.text((column*224+6,63),f'Observed task success mean: {mean}',fill='black')
            endpoints=[r['endpoint_private_diagnostics'] for r in arrays['branches'] if r['origin']==o and r['arm']=='full32' and r['candidate_seed']==c]
            if endpoints and endpoints[0] is not None:
                actual_endpoint=endpoints[0]
                draw.text((column*224+6,780),f'Actual128 lift: {actual_endpoint["height_above_initial_m"]*100:.2f}cm',fill='black')
                draw.text((column*224+6,796),f'Counter contact: {actual_endpoint["counter_contact"]}',fill='black')
            repeated=[r for r in result['branches'] if r['origin']==o and r['arm']=='full32' and r['candidate_seed']==c and r['nominal32_receipt']]
            pictures=[]
            if repeated:
                reference,_=read_bundle(run/'observations'/repeated[0]['nominal32_receipt']['observation'])
                for repeat in repeated:
                    actual,_=read_bundle(run/'observations'/repeat['nominal32_receipt']['observation'])
                    pictures.append({'repeat':repeat['repeat'],'against_repeat':repeated[0]['repeat'],**image_delta(reference,actual)})
            endpoint_repeats.append({'origin':o,'candidate_seed':c,'three_replay_endpoint_diagnostics':endpoints,
                                     'raw_endpoint_image_comparisons':pictures,
                                     'scope':'fixed32 replay sensitivity; continuation streams vary only after this endpoint'})
        for i,a in enumerate(CANDIDATES):
            for b in CANDIDATES[i+1:]:
                d=np.abs(data[a]['actions']-data[b]['actions'])
                diversity.append({'origin':o,'candidate_a':a,'candidate_b':b,'actions_exactly_equal':bool(np.array_equal(data[a]['actions'],data[b]['actions'])),
                                  'coordinatewise_mean_absolute_difference':d.mean(axis=0).tolist(),
                                  'scope':'action diversity only, not prediction quality or task utility'})
        path=output/f'origin{o}-wrist-comparison.png';figure.save(path)
        figures.append({'path':str(path.relative_to(ROOT)),'sha256':sha256_file(path)})
    evidence={'status':'completed','source_commit':arrays['source_commit'],'review_geometry_processing':read(review/'processing.json'),'analysis':arrays,'visual_assessment':visual,
              'judgments_sha256':sha256_file(judgment_path),'public_pack_sha256':public['digest'],
              'result_sha256':sha256_file(run/'result.json'),'protocol_sha256':read(run/'run.json')['protocol_sha256'],
              'action_diversity':diversity,'endpoint_repeatability':endpoint_repeats,'figures':figures,
              'post_outcome_physical_traces':physical_traces,'original_stream195_reproduction':baseline_reproduction,
              'first_new_outcome_unlock_utc':unlock['first_new_outcome_unlock_utc'],
              'pre_outcome_judgment_hashes_preserved':True,
              'post_outcome_actual_inspection':{'independently_reconciled_with_completed_export':True,
                                               'inspection':inspection,'analyst_findings':read(placement_dir/'analyst-inspection.json')},
              'coordinator_terminal':read(source/'coordinator-terminal.json'),'export':read(source/'export.json'),
              'human_ratings_invented':False,'independent_visual_backend_used':False,
              'assistant_baseline_familiarity_and_operational_timing_exposure':True,
              'same_state_development_panel_not_heldout':True}
    publish(output/'completed-comparison.json',evidence)
    print(json.dumps({'output':str(output),'summary':arrays['summary'],'visual':visual},indent=2))


if __name__=='__main__':main()
