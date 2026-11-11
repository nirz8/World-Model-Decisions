"""CPU-only private grading of the prospectively fixed future-evidence cross."""
import argparse,hashlib,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.independent_cases import ORIGINS,PLANS,EVIDENCE,summarize
from wmd.candidate_bundle import read_candidate
from wmd.fixed_forecast import repeated_vector_mean
def read(p):return json.loads(p.read_text())
def bf16(x):
    a=np.asarray(x,dtype=np.float32).copy();u=a.view(np.uint32);return ((u+0x7fff+((u>>16)&1))&np.uint32(0xffff0000)).view(np.float32)
def arrays(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def run(base):
    result=read(base/'indep-01/result.json');assert result['status']=='completed'
    audit=read(base/'audit.json');assert audit['audited'] and audit['all_jobs_terminal']
    assert result['summary']==json.loads(json.dumps(summarize(result['branches'],result['origins'])))
    prep=read(base/'preprocess/report.json');assert prep['cuda_initialized'] is False
    public=base/'preprocess/input';assert all(sha256_file(public/n)==h for n,h in prep['input_sha256'].items())
    keys=read(base/'preprocess/private-key.json');assert sha256_file(base/'preprocess/private-key.json')==prep['private_key_sha256']
    pack=read(public/'pack.json');score_rows=[];errors=[];checks=[];source_controls=[]
    for origin in ORIGINS:
        out=base/f'e{origin}'
        if not (out/'completed.json').exists():continue
        r=read(out/'completed.json');assert r['generation_calls']==26 and len(r['scores'])==18
        stats=read(out/'runtime.json')['stats'];lo=np.array(stats['proprio_min']);hi=np.array(stats['proprio_max'])
        source={}
        for control in r['controls']:
            assert control['exact_actions_images_value'] and control['codec_repeat_exact']
            assert sha256_file(out/control['file'])==control['sha256'];s=arrays(out/control['file']);source[control['plan_steps']]=s
            source_controls.append(control)
            case=next(x for x in pack['cases'] if x['id']==control['id']);candidate,cm=read_candidate(public/'candidates'/case['candidate'],case['input_digest'])
        assert np.array_equal(source[5]['base'][:,:,:5],source[20]['base'][:,:,:5])
        traces=sorted(out.glob('trace*.json'));assert len(traces)==26
        for path in traces:
            t=read(path);assert sha256_file(out/t['file'])==t['sha256'];z=arrays(out/t['file']);assert z['output'].shape==(1,16,11,28,28) and np.isfinite(z['output']).all()
            if t['kind']=='base':assert t['conditioning']==5
            else:
                assert np.array_equal(z['input'][:,:,5],z['output'][:,:,5]) and np.array_equal(z['input'][:,:,5],source[t['plan_steps']]['base'][:,:,5])
                assert t['previous_unchanged'] and t['action_equal'] and t['conditioning']==(6 if t['kind']=='future' else 10)
                if t['kind']=='value':assert t['future_equal'] and np.array_equal(z['input'][:,:,6:10],z['output'][:,:,6:10])
            checks.append({**{k:t[k] for k in ('origin','plan_steps','kind','call','conditioning','steps','seed')},'independent_tensor_check':True})
        oracle_inputs={}
        for score in r['scores']:
            e=score['evidence'];artifact=score['evidence_file'];assert sha256_file(out/artifact['file'])==artifact['sha256']
            evidence=arrays(out/artifact['file']);trace=arrays(out/score['trace_file']);latent=evidence['latent'];assert np.array_equal(trace['input'],latent)
            assert np.array_equal(latent[:,:,:6],source[score['plan_steps']]['base'][:,:,:6])
            scalar=float(np.clip((np.mean(trace['output'][0,:,10],dtype=np.float64)+1)/2,0,1));assert abs(scalar-score['value'])<=1e-6
            key=next(k for k in keys if k['id']==score['id']);case=next(x for x in pack['cases'] if x['id']==score['id'])
            target=arrays(public/'canonical'/(key['id']+'.npz'));true=np.array(key['true_proprio']);normal=2*((true-lo)/(hi-lo))-1
            if e!='native_prediction':
                assert np.array_equal(evidence['encoded'][:,:,:7],source[score['plan_steps']]['clean_encoded'][:,:,:7])
                assert np.array_equal(latent[:,:,7:10],evidence['encoded'][:,:,7:10])
                if e=='actual_endpoint_oracle':
                    injected=bf16(normal);address=(origin,score['plan_steps'])
                    previous=oracle_inputs.setdefault(address,latent);assert np.array_equal(previous,latent),'Actual oracle changed across evaluator repeats'
                else:
                    native=arrays(out/f"{key['id']}-native-r{score['repeat']}.npz");injected=bf16(native['normalized_proprio'])
                tiled=np.tile(injected,1394)[:16*28*28].reshape(16,28,28);assert np.array_equal(latent[0,:,6],tiled)
            pred_prop=repeated_vector_mean(latent[0,:,6]);np.testing.assert_array_equal(pred_prop,evidence['normalized_proprio'])
            mapping={'future_wrist_image':'robot0_eye_in_hand_image','future_image':'robot0_agentview_left_image','future_image2':'robot0_agentview_right_image'}
            per_camera={}
            for p,t in mapping.items():
                assert evidence[p].shape==target[t].shape==(224,224,3) and evidence[p].dtype==np.uint8
                diff=(evidence[p].astype(float)-target[t].astype(float))/255
                per_camera[p]={'mae':float(abs(diff).mean()),'mse':float((diff**2).mean())}
            physical=.5*(pred_prop+1)*(hi-lo)+lo
            errors.append({'origin':origin,'plan_steps':score['plan_steps'],'id':score['id'],'evidence':e,'repeat':score['repeat'],
                'rgb_mae':sum(x['mae'] for x in per_camera.values())/3,'rgb_mse':sum(x['mse'] for x in per_camera.values())/3,
                'normalized_proprio_mae':float(abs(pred_prop-normal).mean()),'eef_position_error_m':float(np.linalg.norm(physical[2:5]-true[2:5])),
                'camera_errors':per_camera,'actual_source_rgb_error_is_zero':e=='actual_endpoint_oracle'})
            score_rows.append({**score,'future_seed_applied':e!='actual_endpoint_oracle'})
    decision=summarize(result['branches'],result['origins'],score_rows) if score_rows else result['summary']
    summary={}
    for e in EVIDENCE:
        rr=[x for x in errors if x['evidence']==e]
        summary[e]={k:float(np.mean([x[k] for x in rr])) if rr else None for k in ('rgb_mae','rgb_mse','normalized_proprio_mae','eef_position_error_m')}
    by_origin=[]
    for o in ORIGINS:
        row={'origin':o,'evidence':{}}
        for e in EVIDENCE:
            rr=[x for x in errors if x['origin']==o and x['evidence']==e]
            if rr:row['evidence'][e]={k:float(np.mean([x[k] for x in rr])) for k in ('rgb_mae','rgb_mse','normalized_proprio_mae','eef_position_error_m')}
        by_origin.append(row)
    headroom=None
    if decision['primary_panel_complete']:headroom=decision['bank_ceiling']-max(decision['first_mean'],decision['always_twenty_mean'])
    paired_baselines=None
    if score_rows:
        cohort=decision['nominal_evidence_eligible_origins'];mm={o:decision['origins'][str(o)] for o in cohort};n=len(cohort)
        paired_baselines={'origins':cohort,'first_mean':sum(x['candidate_means'][5] for x in mm.values())/n,
            'always_twenty_mean':sum(x['candidate_means'][20] for x in mm.values())/n,'joint_mean':sum(x['joint_mean'] for x in mm.values())/n,
            'bank_ceiling':sum(max(x['candidate_means'].values()) for x in mm.values())/n}
    selector_utilities=[]
    if decision['primary_panel_complete']:
        means={o:decision['origins'][str(o)]['candidate_means'] for o in ORIGINS}
        for choices in itertools.product(PLANS,repeat=len(ORIGINS)):
            # JSON-loaded task summary uses string plan keys. This is finite-bank
            # enumeration, not a claim about unseen states or continuation seeds.
            values=[means[o].get(str(p),means[o].get(p)) for o,p in zip(ORIGINS,choices)]
            selector_utilities.append({'plans_by_origin':dict(zip(ORIGINS,choices)),'native_mean':sum(values)/len(values)})
    return {'status':'completed','decision':decision,'evidence_comparison_ran':bool(score_rows),'forecast_errors_mean':summary,
         'forecast_errors_by_origin':by_origin,'forecast_errors':errors,'scores':score_rows,'independent_tensor_checks':checks,
         'regeneration_controls':source_controls,'headroom_over_best_fixed_recipe':headroom,'paired_evidence_baselines':paired_baselines,'audit':audit,
         'all_16_plan_selectors':selector_utilities,
         'oracle_seed_note':'Raw oracle rows carry the matched predicted repeat seed as a label; it is not applied to the actual future. Same oracle tensor reused across three value seeds.',
         'interpretation_scope':'Four prospective new reset origins; actual endpoint is analyst oracle, no trained predictor upgrade, generic visual judge or population claim.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=ROOT/'outputs/independent_cases_2026-11-11/mirror');a=p.parse_args();r=run(a.base)
    with (a.base/'analysis.json').open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'status':r['status'],'decision':r['decision'],'forecast_errors_mean':r['forecast_errors_mean']},indent=2))
