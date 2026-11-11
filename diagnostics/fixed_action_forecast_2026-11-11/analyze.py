"""Private CPU audit after inference: immutable tensors, fidelity, decision utility."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.candidate_bundle import read_candidate,CAMERAS
from wmd.fixed_forecast import analyze_scores,require_protocol,repeated_vector_mean

def read(p):return json.loads(p.read_text())
def run(base):
    freeze=read(base/'freeze02.json');cfg=read(ROOT/'configs/fixed-action-forecast-2026-11-11.json');require_protocol(cfg)
    assert sha256_file(ROOT/'configs/fixed-action-forecast-2026-11-11.json')==freeze['config_sha256']
    assert sha256_file(base/'private-key.json')==freeze['private_key_sha256']
    for n,h in freeze['input_sha256'].items():assert sha256_file(base/'input'/n)==h
    keys=read(base/'private-key.json');cases=read(base/'input/pack.json')['cases']
    results=[];audit=[];fidelity=[];scores=[]
    preprocess=read(base/'preprocess/report.json');assert preprocess['cuda_initialized'] is False
    for origin in cfg['origins']:
        out=base/('e210-02' if origin==210 else f'e{origin}')
        if not (out/'completed.json').exists():
            return {'status':'stopped','completed_origins':[r['origin'] for r in results],
                    'failure':read(out/'failure.json') if (out/'failure.json').exists() else None,
                    'partial_generation_calls':sum(len(list((base/n).glob('request*.json'))) for n in ('e210','e210-02','e211','e212','e213')),
                    'new_task_rollouts':0,'ranking_comparison_complete':False}
        result=read(out/'completed.json');assert result['origin']==origin and result['structural_gate_passed'] and result['generation_calls']==38
        results.append(result);runtime=read(out/'runtime.json');stats=runtime['stats']
        base_latents={}
        for b in result['base_controls']:
            assert b['exact_actions_images_value'];case=next(c for c in cases if c['id']==b['id'])
            arrays,cm=read_candidate(base/'input/candidates'/case['candidate'],case['input_digest'])
            assert cm['value']==b['value']
            with np.load(out/b['trace_file'],allow_pickle=False) as z:base_latents[b['plan_steps']]=z['output']
        assert np.array_equal(base_latents[5][:,:,:5],base_latents[20][:,:,:5]),'Current conditioning differs across regenerated plans'
        traces=sorted(out.glob('trace*.json'));assert len(traces)==38
        for path in traces:
            t=read(path);assert sha256_file(out/t['file'])==t['sha256']
            with np.load(out/t['file'],allow_pickle=False) as z:
                output=z['output'];assert output.shape==(1,16,11,28,28) and np.isfinite(output).all()
                if t['kind']!='base':
                    previous=z['input'];assert np.array_equal(previous[:,:,5],output[:,:,5])
                    assert np.array_equal(output[:,:,5],base_latents[t['plan_steps']][:,:,5])
                    assert t['previous_unchanged'] and t['action_equal']
                    assert t['num_conditional_frames']==(6 if t['kind']=='future' else 10)
                    if t['kind']=='value':assert np.array_equal(previous[:,:,6:10],output[:,:,6:10]) and t['future_equal']
            audit.append({**{k:t[k] for k in ('origin','kind','call','num_steps','seed','num_conditional_frames')},'independent_tensor_check':True})
        # Verify both value budgets reused each exact future, not just equal scores.
        for f in result['future_predictions']:
            assert sha256_file(out/f['file'])==f['sha256']
            matching=[s for s in result['scores'] if all(s[k]==f[k] for k in ('id','future_steps','repeat'))]
            assert {s['value_steps'] for s in matching}=={1,20}
            with np.load(out/f['trace_file'],allow_pickle=False) as z:future=z['output']
            with np.load(out/f['file'],allow_pickle=False) as z:
                pred={k:z[k] for k in z.files};np.testing.assert_array_equal(pred['normalized_proprio'],repeated_vector_mean(future[0,:,6]))
            for s in matching:
                with np.load(out/s['trace_file'],allow_pickle=False) as z:
                    assert np.array_equal(z['input'],future)
                    value=float(np.clip((np.mean(z['output'][0,:,10],dtype=np.float64)+1)/2,0,1))
                assert abs(value-s['value'])<=1e-6,(value,s['value'])
            key=next(k for k in keys if k['id']==f['id']);target_file=base/'preprocess'/(key['target_raw_sha256']+'.npz')
            assert sha256_file(target_file)==preprocess['files'][target_file.name]['sha256']
            with np.load(target_file,allow_pickle=False) as z:target={k:z[k] for k in z.files}
            mapping={'future_wrist_image':'robot0_eye_in_hand_image','future_image':'robot0_agentview_left_image','future_image2':'robot0_agentview_right_image'}
            cameras={}
            for a,b in mapping.items():
                assert pred[a].shape==target[b].shape==(224,224,3)
                diff=(pred[a].astype(float)-target[b].astype(float))/255
                cameras[a]={'mae':float(np.mean(abs(diff))),'mse':float(np.mean(diff**2))}
            minimum=np.array(stats['proprio_min']);maximum=np.array(stats['proprio_max']);true=np.array(key['true_proprio'])
            norm=2*(true-minimum)/(maximum-minimum)-1
            decoded=.5*(pred['normalized_proprio']+1)*(maximum-minimum)+minimum
            fidelity.append({**f,'camera_errors':cameras,'rgb_mae':sum(x['mae'] for x in cameras.values())/3,
                             'rgb_mse':sum(x['mse'] for x in cameras.values())/3,
                             'normalized_proprio_mae':float(np.mean(abs(pred['normalized_proprio']-norm))),
                             'eef_position_error_m':float(np.linalg.norm(decoded[2:5]-true[2:5]))})
        scores.extend(result['scores'])
    decision=analyze_scores(scores,keys)
    fidelity_summary={}
    for f in (1,20):
        rows=[r for r in fidelity if r['future_steps']==f]
        fidelity_summary[str(f)]={k:float(np.mean([r[k] for r in rows])) for k in ('rgb_mae','rgb_mse','normalized_proprio_mae','eef_position_error_m')}
    paired_fidelity={}
    for metric in ('rgb_mae','rgb_mse','normalized_proprio_mae','eef_position_error_m'):
        by_origin=[]
        for o in cfg['origins']:
            means={f:float(np.mean([r[metric] for r in fidelity if r['origin']==o and r['future_steps']==f])) for f in (1,20)}
            by_origin.append({'origin':o,'future1':means[1],'future20':means[20],'twenty_minus_one':means[20]-means[1]})
        paired_fidelity[metric]={'by_origin':by_origin,'mean_delta':sum(x['twenty_minus_one'] for x in by_origin)/4,
                                 'origins_with_lower_error_at20':sum(x['twenty_minus_one']<0 for x in by_origin)}
    joint_source=read(ROOT/'outputs/coffee_sampling_followup_2026-11-11/sampling-01/mirror/sampling-01/frozen-plans-and-selectors.json')
    joint_rows=[]
    for o in cfg['origins']:
        selected=joint_source['native_selected'][str(o)]
        key=next(k for k in keys if k['origin']==o and k['plan_steps']==selected)
        joint_rows.append({'origin':o,'selected':selected,'native_mean':sum(key['successes'])/3})
    decision['joint_value_baseline']={'origins':joint_rows,'native_mean':sum(k['native_mean'] for k in joint_rows)/4}
    unchanged={n:sha256_file(Path(n))==h for n,h in freeze['prior_evidence_hashes'].items()};assert all(unchanged.values())
    return {'status':'completed','decision':decision,'scores':scores,'forecast_errors':fidelity,'forecast_errors_mean':fidelity_summary,'paired_forecast_errors':paired_fidelity,
            'independent_tensor_audit':audit,'generation_calls':len(audit)+2,'matrix_generation_calls':len(audit),'preserved_setup_regenerations':2,'task_rollouts_reused':24,'new_task_rollouts':0,
            'prior_sampling_evidence_hashes_unchanged':unchanged,'raw_output_bytes':sum(p.stat().st_size for n in ('e210','e210-02','e211','e212','e213') for p in (base/n).rglob('*') if p.is_file()),
            'scope':'Four inspected origins, only210 utility informative; conditional-helper intervention, no generalization or trained-planner qualification.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=ROOT/'outputs/fixed_action_forecast_2026-11-11');a=p.parse_args()
    result=run(a.base)
    with (a.base/'analysis.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:result[k] for k in ('status',) if k in result} | ({'cells':{k:v['native_mean'] for k,v in result['decision']['cells'].items()},'forecast_errors_mean':result['forecast_errors_mean']} if result['status']=='completed' else result)))
