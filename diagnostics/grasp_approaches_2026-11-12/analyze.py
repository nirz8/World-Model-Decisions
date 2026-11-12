"""Independent NumPy action/prefix/value/codec audit and private outcome join."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.grasp_approaches import ORIGINS,PLANS,EVIDENCE,summarize,action_normalization,edit_actions
from wmd.fixed_forecast import repeated_vector_mean
def read(p):return json.loads(Path(p).read_text())
def arrays(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def bf16(a):
    a=np.asarray(a,dtype=np.float32).copy();u=a.view(np.uint32);return ((u+0x7fff+((u>>16)&1))&np.uint32(0xffff0000)).view(np.float32)
def run(base):
    result=read(base/'grasp-01/result.json');audit=read(base/'audit.json');assert result['status']=='completed' and audit['audited'] and audit['all_jobs_terminal']
    allocation=read(base/'allocation.json');assert all(sha256_file(base/'source-input'/n)==h for n,h in allocation['source_input_sha256'].items())
    source_cases=read(base/'source-input/pack.json')['cases'];original_stats=read(base/'source-input/action-stats.json')
    prep=read(base/'preprocess/report.json');assert not prep['cuda_initialized']
    public=base/'preprocess/input';assert all(sha256_file(public/n)==h for n,h in prep['input_sha256'].items())
    keys=read(base/'preprocess/private-key.json');assert sha256_file(base/'preprocess/private-key.json')==prep['private_key_sha256']
    scores=[];errors=[];checks=[];action_checks=[]
    def checked(folder,file):
        assert sha256_file(folder/file['file'])==file['sha256'];return arrays(folder/file['file'])
    for origin in ORIGINS:
        folder=base/f'prepare-e{origin}';prepared=read(folder/'completed.json');source=checked(folder,prepared['source']);stats=read(folder/'runtime.json')['stats']
        assert prepared['generation_calls']==25 and len(prepared['scores'])==12 and set(prepared['plans'])==set(PLANS)
        assert all(np.array_equal(stats[k],original_stats[k]) for k in stats)
        source_case=next(x for x in source_cases if x['origin']==origin);original_actions=arrays(base/'source-input/candidates'/source_case['candidate']/'candidate.npz')['actions']
        post=base/f'post-e{origin}';scored=read(post/'completed.json') if (post/'completed.json').exists() else None
        if scored:assert scored['generation_calls']==24 and len(scored['scores'])==24
        conditions={}
        for plan in PLANS:
            details=prepared['plans'][plan];z=checked(folder,details['conditioned']);latent=z['latent'];conditions[plan]=latent
            np.testing.assert_array_equal(z['desired_actions'],edit_actions(original_actions,plan))
            assert np.array_equal(latent[:,:,:5],source['base'][:,:,:5]) and np.array_equal(latent[:,:,6:],source['base'][:,:,6:])
            if plan=='base':assert np.array_equal(latent,source['base'])
            else:
                norm=action_normalization(z['desired_actions'],stats);tile=np.tile(norm.reshape(-1),56).reshape(16,28,28)
                assert np.array_equal(latent[0,:,5],tile)
            candidate=arrays(base/'grasp-01/candidates'/details['candidate']/'candidate.npz');np.testing.assert_array_equal(candidate['actions'],z['actions'])
            assert np.max(abs(z['actions']-z['desired_actions']))<=1e-6
            action_checks.append({'origin':origin,'plan':plan,'current_and_nonaction_slots_exact':True,'injection_matches_official_layout':True,'action_roundtrip_max_abs':float(np.max(abs(z['actions']-z['desired_actions'])))})
        stage_rows=[(folder,prepared['scores'])]+([(post,scored['scores'])] if scored else [])
        for stage,rows in stage_rows:
            traces=[read(p) for p in sorted(stage.glob('trace*.json'))];assert len(traces)==(25 if stage==folder else 24)
            for trace in traces:
                z=checked(stage,trace);assert z['output'].shape==(1,16,11,28,28) and np.isfinite(z['output']).all()
                if trace['kind']=='base':assert trace['conditioning']==5 and trace['steps']==5 and trace['seed']==195 and np.array_equal(z['output'],source['base']);continue
                condition=conditions[trace['plan']];assert np.array_equal(z['input'][:,:,:6],condition[:,:,:6]) and np.array_equal(z['input'][:,:,:6],z['output'][:,:,:6])
                assert trace['conditioning']==(6 if trace['kind']=='future' else 10) and trace['previous_unchanged'] and trace['action_equal']
                assert trace['steps']==(1 if trace['kind']=='future' else 20) and trace['seed']==(305 if trace['kind']=='future' else 405)+trace['repeat']
                if trace['kind']=='value':assert trace['future_equal'] and np.array_equal(z['input'][:,:,6:10],z['output'][:,:,6:10])
                else:
                    f=prepared['plans'][trace['plan']]['future_files'][trace['repeat']];native=checked(folder,f);np.testing.assert_array_equal(z['output'],native['latent'])
                checks.append({'origin':origin,'plan':trace['plan'],'kind':trace['kind'],'stage':stage.name,'repeat':trace['repeat'],'seed':trace['seed'],'steps':trace['steps'],'prefix_verified':True})
            for score in rows:
                plan,e,repeat=score['plan'],score['evidence'],score['repeat'];evidence=checked(stage,score['evidence_file']);z=arrays(stage/score['trace_file'])
                np.testing.assert_array_equal(evidence['latent'],z['input'])
                scalar=float(np.clip((np.mean(z['output'][0,:,10],dtype=np.float64)+1)/2,0,1));assert abs(scalar-score['value'])<=1e-6 and score['value_seed']==405+repeat
                scores.append({**score,'source_future_seed':None if e=='actual_endpoint_oracle' else 305+repeat})
                key=next((x for x in keys if x['origin']==origin and x['plan']==plan),None)
                if key is None:continue
                target=arrays(public/'canonical'/f'e{origin}-{plan}.npz');actual=arrays(public/'actuals'/f'e{origin}-{plan}'/'observation.npz')
                true=np.concatenate([actual[k] for k in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')]);np.testing.assert_array_equal(true,key['true_proprio'])
                lo,hi=np.asarray(stats['proprio_min']),np.asarray(stats['proprio_max']);normal=2*((true-lo)/(hi-lo))-1;latent=evidence['latent'];prop=repeated_vector_mean(latent[0,:,6]);np.testing.assert_array_equal(prop,evidence['normalized_proprio'])
                if e!='native_prediction':
                    assert np.array_equal(evidence['encoded'][:,:,:7],source['clean_encoded'][:,:,:7]) and np.array_equal(latent[:,:,7:10],evidence['encoded'][:,:,7:10])
                    expected=bf16(normal if e=='actual_endpoint_oracle' else checked(folder,prepared['plans'][plan]['future_files'][repeat])['normalized_proprio'])
                    np.testing.assert_array_equal(latent[0,:,6],np.tile(expected,1394)[:12544].reshape(16,28,28))
                camera={}
                for a,b in [('future_wrist_image','robot0_eye_in_hand_image'),('future_image','robot0_agentview_left_image'),('future_image2','robot0_agentview_right_image')]:
                    assert evidence[a].shape==target[b].shape==(224,224,3) and evidence[a].dtype==np.uint8
                    diff=(evidence[a].astype(float)-target[b].astype(float))/255;camera[a]={'mae':float(abs(diff).mean()),'mse':float((diff**2).mean())}
                physical=.5*(prop+1)*(hi-lo)+lo
                errors.append({'origin':origin,'plan':plan,'evidence':e,'repeat':repeat,'rgb_mae':sum(x['mae'] for x in camera.values())/3,'rgb_mse':sum(x['mse'] for x in camera.values())/3,
                    'normalized_proprio_mae':float(abs(prop-normal).mean()),'eef_position_error_m':float(np.linalg.norm(physical[2:5]-true[2:5])),'camera_errors':camera})
        if scored:
            for plan in PLANS:
                rows=[x for x in scored['scores'] if x['plan']==plan and x['evidence']=='actual_endpoint_oracle'];assert len(rows)==3
                assert all(np.array_equal(arrays(post/x['trace_file'])['input'],arrays(post/rows[0]['trace_file'])['input']) for x in rows)
    decision=summarize(result['new_branches'],result['baseline'],scores)
    paired=None
    eligible=decision['evidence_origins']
    if eligible:
        means={o:decision['origins'][str(o)]['means'] for o in eligible}
        paired={'origins':eligible,'fixed_plan_means':{p:sum(x[p] for x in means.values())/len(means) for p in PLANS},
            'uniform_mean':sum(sum(x.values())/4 for x in means.values())/len(means),'bank_ceiling':sum(max(x.values()) for x in means.values())/len(means)}
        paired['headroom_over_best_fixed_recipe']=paired['bank_ceiling']-max(paired['fixed_plan_means'].values())
        for e,cell in decision['evidence_cells'].items():
            cell['selection_regret']=paired['bank_ceiling']-cell['native_mean']
            for choice in cell['choices']:
                ordered=sorted(choice['values'].values(),reverse=True);choice['value_margin']=ordered[0]-ordered[1]
                choice['seedwise_native_mean']=sum(means[choice['origin']][p] for p in choice['seedwise_choices'])/3
    error_means={e:{k:float(np.mean([x[k] for x in errors if x['evidence']==e])) if any(x['evidence']==e for x in errors) else None for k in ('rgb_mae','rgb_mse','normalized_proprio_mae','eef_position_error_m')} for e in EVIDENCE}
    secondary=read(base/'secondary-analysis-freeze.json');assert secondary['gamma']==.99 and secondary['primary_success_utility_unchanged'] and secondary['selector_unchanged']
    all_rows=result['new_branches']+result['baseline'];returns={}
    for o in eligible:
        returns[o]={p:sum((.99**max(x['actions']-128-1,0) if x['success'] else 0.) for x in all_rows if x['origin']==o and x['plan']==p)/3 for p in PLANS}
    value_diagnostic={'declaration':secondary,'analytic_discounted_returns':returns,'evidence':{}}
    for e,cell in decision['evidence_cells'].items():
        errors_v=[choice['values'][p]-returns[choice['origin']][p] for choice in cell['choices'] for p in PLANS]
        value_diagnostic['evidence'][e]={'value_mae':float(np.mean(np.abs(errors_v))) if errors_v else None,'value_mse':float(np.mean(np.square(errors_v))) if errors_v else None,
            'chosen_analytic_discounted_return':sum(returns[x['origin']][x['chosen']] for x in cell['choices'])/len(cell['choices']) if cell['choices'] else None}
    enumeration=[]
    if decision['complete']:
        for choices in itertools.product(PLANS,repeat=4):enumeration.append({'plans_by_origin':dict(zip(ORIGINS,choices)),'native_mean':sum(decision['origins'][str(o)]['means'][p] for o,p in zip(ORIGINS,choices))/4})
    by_origin=[{'origin':o,'evidence':{e:{k:float(np.mean([x[k] for x in errors if x['origin']==o and x['evidence']==e])) for k in ('rgb_mae','rgb_mse','normalized_proprio_mae','eef_position_error_m')} for e in EVIDENCE if any(x['origin']==o and x['evidence']==e for x in errors)}} for o in ORIGINS]
    fidelity_pairs=[]
    for o in eligible:
        for p in PLANS:
            cells={e:[x for x in errors if x['origin']==o and x['plan']==p and x['evidence']==e] for e in EVIDENCE}
            assert all(len(x)==3 for x in cells.values())
            fidelity_pairs.append({'origin':o,'plan':p,'reencoded_minus_actual_error':{k:float(np.mean([x[k] for x in cells['reencoded_prediction']])-np.mean([x[k] for x in cells['actual_endpoint_oracle']])) for k in error_means['native_prediction']}})
    return {'status':'completed','decision':decision,'paired_evidence_baselines':paired,'secondary_value_diagnostic':value_diagnostic,'forecast_errors_mean':error_means,'forecast_errors_by_origin':by_origin,'forecast_errors':errors,'candidate_level_fidelity_pairs':fidelity_pairs,'scores':scores,'independent_tensor_checks':checks,'independent_action_checks':action_checks,
        'all_256_selectors':enumeration,'audit':audit,'scope':'Existing development states; actual endpoint oracle is hindsight observable evidence, not a trained predictor or guaranteed utility oracle.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=ROOT/'outputs/grasp_approaches_2026-11-12/mirror');a=p.parse_args();r=run(a.base)
    with (a.base/'analysis.json').open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'decision':r['decision'],'forecast_errors_mean':r['forecast_errors_mean']},indent=2))
