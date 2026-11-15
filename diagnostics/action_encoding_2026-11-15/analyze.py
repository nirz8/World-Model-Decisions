"""Independent CPU tensor/metric audit; actual targets are analyst-only inputs."""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.action_encoding import ORIGINS,PLANS,REPRESENTATIONS,require_protocol,action_effect_error
from wmd.fixed_forecast import repeated_vector_mean,validate_public
from wmd.candidate_bundle import read_candidate

def read(p):return json.loads(p.read_text())
def load(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def avg(rows,key):return float(np.mean([r[key] for r in rows]))

def analyze(base,mirror):
    cfg=read(ROOT/'configs/action-encoding-2026-11-15.json');require_protocol(cfg)
    freeze=read(base/'freeze04.json');assert sha256_file(base/'private/key.json')==freeze['private_key_sha256']
    assert freeze==read(mirror/'freeze04.json')
    assert all(sha256_file(mirror/'source04'/n)==h for n,h in freeze['source_sha256'].items())
    assert all(sha256_file(mirror/'input'/n)==h for n,h in freeze['input_sha256'].items())
    unchanged={n:sha256_file(ROOT/n)==h for n,h in freeze['prior_evidence_sha256'].items()};assert all(unchanged.values())
    coordinator=read(mirror/'coordinator-result.json');closing=read(mirror/'closing.json')
    if coordinator['status']!='completed':
        resumed=read(mirror/'resume-unlaunched-e212.json')
        assert resumed['previous_e212_model_calls']==0 and resumed['new_task_trials']==0 and resumed['no_replacement']
        assert coordinator['status']=='stopped'
        assert [(x['stage'],x['exit_code']) for x in coordinator['stages']]==[
            ('preflight02_reused',0),('e210-02',0),('e211-02',0),('e212',1),('e213',0)]
        assert closing['jobs']['ae03-resume-e212']['state']=='succeeded'
    for s in ('e210-02','e211-02','e212','e213'):
        assert closing['jobs']['ae03-'+s]['state']=='succeeded'
    variants=read(mirror/'preflight02/report.json');assert variants['status']=='completed'
    sealed=read(mirror/'sealed-variants03.json')['files']
    assert all(sha256_file(mirror/'preflight02'/n)==h for n,h in sealed.items())
    keys={x['id']:x for x in read(base/'private/key.json')}
    pack=validate_public(read(mirror/'input/pack.json'));cases={x['id']:x for x in pack['cases']}
    targets_report=read(base/'private/targets/report.json')
    by_id={};fidelity=[];scores=[];audits=[];duplicates=[];contexts=[];raw_replays=[];physical_checks=[];archived_format=[]
    mapping={'future_wrist_image':'robot0_eye_in_hand_image','future_image':'robot0_agentview_left_image','future_image2':'robot0_agentview_right_image'}
    for cid,k in keys.items():
        p=base/'private/targets'/(k['target_raw_sha256']+'.npz')
        assert sha256_file(p)==targets_report['files'][p.name]['sha256']
        by_id[cid]={'target':load(p),'true':np.array(k['true_proprio'],float),'case':cases[cid]}
    for origin in ORIGINS:
        out=mirror/(f'e{origin}-02' if origin in (210,211) else f'e{origin}')
        result=read(out/'completed.json');assert result['status']=='completed' and result['origin']==origin
        assert len(result['forecasts'])==len(result['scores'])==18
        traces={x['file']:x for x in [read(p) for p in sorted(out.glob('trace*.json'))]}
        assert len(traces)==result['generation_calls']==(37 if origin in (210,211) else 36)
        stats=read(out/'runtime.json')['stats'];minimum=np.array(stats['proprio_min']);maximum=np.array(stats['proprio_max'])
        inputs={}
        for cid,c in cases.items():
            if c['origin']!=origin:continue
            original=load(mirror/'input/latents'/(cid+'.npz'))['base']
            frames=load(mirror/'preflight02'/(cid+'.npz'))
            candidate,cm=read_candidate(mirror/'input/candidates'/c['candidate'],c['input_digest'])
            # The installed CUDA decoder is admitted in the immutable worker.
            # Float64 CPU means provide an independent numerical check, not a
            # replacement for the bit-exact native-CUDA assertion.
            normalized={n:frames[n].reshape(56,32,7).mean(0,dtype=np.float64) for n in REPRESENTATIONS}
            for name in REPRESENTATIONS:
                err=float(np.max(abs(normalized[name]-normalized['raw'])))
                assert err<1e-6
                physical_checks.append({'id':cid,'representation':name,'cpu_mean_vs_raw_max_abs':err})
            np.testing.assert_array_equal(frames['raw'],original[0,:,5])
            np.testing.assert_array_equal(np.sort(frames['permuted'].reshape(56,32,7),axis=0),np.sort(frames['raw'].reshape(56,32,7),axis=0))
            inputs[cid]=(original,frames)
        current_prefixes=[x[0][:,:,:5] for x in inputs.values()]
        np.testing.assert_array_equal(current_prefixes[0],current_prefixes[1])
        for t in traces.values():
            assert sha256_file(out/t['file'])==t['sha256']
            data=load(out/t['file']);before,after=data['input'],data['output']
            assert before.shape==after.shape==(1,16,11,28,28) and np.isfinite(before).all() and np.isfinite(after).all()
            assert t['previous_unchanged'] and t['prefix_equal']
            np.testing.assert_array_equal(before[:,:,:6],after[:,:,:6])
            original,frames=inputs[t['id']]
            np.testing.assert_array_equal(before[:,:,:5],original[:,:,:5])
            if t['kind'] in ('future','duplicate'):
                assert t['conditioning']==6 and t['steps']==cfg['future_steps']
                np.testing.assert_array_equal(before[0,:,5],frames[t['representation']])
                np.testing.assert_array_equal(before[:,:,6:],original[:,:,6:])
            else:
                assert t['kind']=='value' and t['conditioning']==10 and t['steps']==cfg['value_steps'] and t['future_equal']
                np.testing.assert_array_equal(before[0,:,5],frames['command_only'])
                np.testing.assert_array_equal(before[:,:,6:10],after[:,:,6:10])
            audits.append({'origin':origin,'call':t['call'],'kind':t['kind'],'id':t['id'],'representation':t['representation'],'independent_prefix_audit':True})
        for r in result['source_replays']:
            assert r['context_replay_exact'] and r['new_proposal_generations']==0 and r['physical_commands_bit_equal']
            contexts.append(r)
        for d in result['duplicates']:
            assert d['exact']
            a,b=(load(out/d[x])['output'] for x in ('original_trace','duplicate_trace'))
            np.testing.assert_array_equal(a,b);duplicates.append({'origin':origin,**d})
        old=ROOT/'outputs/fixed_action_forecast_2026-11-11'/('e210-02' if origin==210 else f'e{origin}')
        previous=read(old/'completed.json')
        for f in result['forecasts']:
            assert sha256_file(out/f['file'])==f['sha256']
            pred=load(out/f['file']);latent=load(out/f['trace_file'])['output']
            np.testing.assert_array_equal(pred['normalized_proprio'],repeated_vector_mean(latent[0,:,6]))
            cid=f['id'];k=keys[cid];target=by_id[cid]['target'];true=by_id[cid]['true']
            normalized_true=2*(true-minimum)/(maximum-minimum)-1
            physical=(pred['normalized_proprio'].astype(float)+1)*.5*(maximum-minimum)+minimum
            errors={a:float(np.mean(abs((pred[a].astype(float)-target[b].astype(float))/255))) for a,b in mapping.items()}
            row={**f,'rgb_mae':float(np.mean(list(errors.values()))),'normalized_proprio_mae':float(np.mean(abs(pred['normalized_proprio']-normalized_true))),
                'eef_position_error_m':float(np.linalg.norm(physical[2:5]-true[2:5])),'predicted_proprio':physical.tolist(),'true_proprio':true.tolist()}
            fidelity.append(row)
            by_id[cid].setdefault('predictions',{})[f['representation'],f['repeat']]=(pred,physical)
            if f['representation']=='raw':
                oldf=next(x for x in previous['future_predictions'] if x['id']==cid and x['future_steps']==20 and x['repeat']==f['repeat'])
                prior=load(old/oldf['trace_file'])['output']
                raw_replays.append({'origin':origin,'id':cid,'repeat':f['repeat'],'latent_exact':bool(np.array_equal(latent,prior)),'latent_max_abs_difference':float(np.max(abs(latent-prior)))})
        for s in result['scores']:
            f=next(f for f in result['forecasts'] if f['file']==s['future_file'])
            future=load(out/f['trace_file'])['output'];v=load(out/s['trace_file'])
            np.testing.assert_array_equal(v['input'][:,:,:5],future[:,:,:5])
            np.testing.assert_array_equal(v['input'][:,:,6:],future[:,:,6:])
            value=float(np.clip((np.mean(v['output'][0,:,10],dtype=np.float64)+1)/2,0,1))
            assert abs(value-s['value'])<=1e-6
            scores.append(s)
            if s['representation']=='raw':
                # Secondary saved-data control. Exact raw-future replay lets us
                # compare old raw-action V20 with new common-format V20, at the
                # same seed and future, without another model request.
                oldscore=next(x for x in previous['scores'] if x['id']==s['id'] and x['future_steps']==20 and x['value_steps']==20 and x['repeat']==s['repeat'])
                oldtrace=read(old/oldscore['trace_file'].replace('.npz','.json').replace('call','trace'))
                assert oldtrace['seed']==cfg['value_seeds'][s['repeat']] and oldtrace['num_steps']==20
                oldinput=load(old/oldscore['trace_file'])['input']
                identical_context=bool(np.array_equal(oldinput[:,:,:5],v['input'][:,:,:5]) and np.array_equal(oldinput[:,:,6:],v['input'][:,:,6:]))
                archived_format.append({'origin':origin,'id':s['id'],'plan':s['plan'],'repeat':s['repeat'],
                    'same_context_and_future_except_action':identical_context,
                    'old_raw_action_value':oldscore['value'],'new_command_only_action_value':s['value'],
                    'value_delta':s['value']-oldscore['value'],
                    'status':'descriptive_secondary_archived_control' if identical_context else 'not_comparable'})
    assert len(audits)==146 and len(fidelity)==len(scores)==72 and len(duplicates)==2
    expected={(o,p,rep,r) for o in ORIGINS for p in PLANS for rep in REPRESENTATIONS for r in range(3)}
    for records in (fidelity,scores):
        assert {(x['origin'],x['plan'],x['representation'],x['repeat']) for x in records}==expected
    assert {kind:sum(x['kind']==kind for x in audits) for kind in ('future','value','duplicate')}=={'future':72,'value':72,'duplicate':2}
    effects=[];sensitivity=[];noise=[]
    for o in ORIGINS:
        ids={p:next(cid for cid,k in keys.items() if k['origin']==o and k['plan_steps']==p) for p in PLANS}
        for rep in REPRESENTATIONS:
            for repeat in range(3):
                a,b=(by_id[ids[p]] for p in PLANS)
                pa,xa=a['predictions'][rep,repeat];pb,xb=b['predictions'][rep,repeat]
                effects.append({'origin':o,'representation':rep,'repeat':repeat,**action_effect_error(xa,xb,a['true'],b['true']),
                    'rgb_effect_mae':float(np.mean([np.mean(abs(((pb[k].astype(float)-pa[k].astype(float))-(b['target'][v].astype(float)-a['target'][v].astype(float)))/255)) for k,v in mapping.items()]))})
            for p in PLANS:
                case=by_id[ids[p]]
                for r1,r2 in itertools.combinations(range(3),2):
                    a,xa=case['predictions'][rep,r1];b,xb=case['predictions'][rep,r2]
                    noise.append({'origin':o,'plan':p,'representation':rep,'eef_distance_m':float(np.linalg.norm(xa[2:5]-xb[2:5])),
                        'rgb_mae':float(np.mean([np.mean(abs((a[k].astype(float)-b[k].astype(float))/255)) for k in mapping]))})
        for p in PLANS:
            case=by_id[ids[p]]
            for rep in ('command_only','permuted'):
                for repeat in range(3):
                    a,xa=case['predictions']['raw',repeat];b,xb=case['predictions'][rep,repeat]
                    sensitivity.append({'origin':o,'plan':p,'representation':rep,'repeat':repeat,'eef_distance_m':float(np.linalg.norm(xa[2:5]-xb[2:5])),
                        'rgb_mae':float(np.mean([np.mean(abs((a[k].astype(float)-b[k].astype(float))/255)) for k in mapping]))})
    summaries={};per_origin=[];choices={}
    for rep in REPRESENTATIONS:
        fs=[x for x in fidelity if x['representation']==rep];es=[x for x in effects if x['representation']==rep]
        summaries[rep]={k:avg(fs,k) for k in ('rgb_mae','normalized_proprio_mae','eef_position_error_m')}
        summaries[rep].update({k:avg(es,k) for k in ('eef_effect_error_m','predicted_effect_size_m','actual_effect_size_m','rgb_effect_mae')})
        choices[rep]=[]
        for o in ORIGINS:
            means={p:float(np.mean([s['value'] for s in scores if s['origin']==o and s['plan']==p and s['representation']==rep])) for p in PLANS}
            selected=max(PLANS,key=means.__getitem__)
            key=next(k for k in keys.values() if k['origin']==o and k['plan_steps']==selected)
            choices[rep].append({'origin':o,'mean_values':means,'selected':selected,'saved_successes':key['successes'],'native_success_mean':float(np.mean(key['successes']))})
    for o in ORIGINS:
        values={rep:avg([x for x in effects if x['origin']==o and x['representation']==rep],'eef_effect_error_m') for rep in REPRESENTATIONS}
        per_origin.append({'origin':o,**values,'command_only_improves':values['command_only']<values['raw']})
    improvement=1-summaries['command_only']['eef_effect_error_m']/summaries['raw']['eef_effect_error_m']
    absolute_change=summaries['command_only']['eef_position_error_m']/summaries['raw']['eef_position_error_m']-1
    improved=sum(x['command_only_improves'] for x in per_origin)
    gate={'effect_error_reduction_fraction':improvement,'origins_improved':improved,'absolute_eef_error_increase_fraction':absolute_change,
        'material_screen_pass':bool(improvement>=cfg['material_improvement_fraction'] and improved>=cfg['minimum_origins_improved'] and absolute_change<=cfg['maximum_absolute_eef_error_increase_fraction']),
        'interpretation':'Preregistered practical development screen, not a population significance test or choice-gain validation.'}
    return {'status':'completed','generation_calls':len(audits),'forecasts':len(fidelity),'scores':len(scores),'new_simulator_trials':0,
        'summary':summaries,'primary_gate':gate,'effect_error_by_origin':per_origin,
        'choices':choices,'chosen_saved_successes':{rep:sum(sum(x['saved_successes']) for x in rows) for rep,rows in choices.items()},
        'sampled_future_sensitivity':sensitivity,'within_plan_sampling_variation':noise,'action_effect_rows':effects,'fidelity_rows':fidelity,
        'independent_tensor_audit':audits,'independent_cpu_command_checks':physical_checks,'native_command_admissions':contexts,
        'exact_repeat_controls':duplicates,'raw_forecast_archive_comparisons':raw_replays,'prior_evidence_unchanged':unchanged,
        'archived_value_format_control':archived_format,
        'scheduler_result':coordinator,'unlaunched_slot_resume_used':coordinator['status']!='completed',
        'scope':'Four previously inspected origins and eight saved plans; only210 distinguishes utility; no fresh task trials, training, judge, or validated control/generalization gain.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=ROOT/'outputs/action_encoding_2026-11-15');p.add_argument('--mirror',type=Path);a=p.parse_args()
    report=analyze(a.base,a.mirror or a.base/'mirror')
    with (a.base/'analysis.json').open('x') as f:json.dump(report,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:report[k] for k in ('status','summary','primary_gate','chosen_saved_successes')}))
