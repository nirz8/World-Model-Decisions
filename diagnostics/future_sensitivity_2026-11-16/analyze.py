"""Independent CPU reconstruction of saved-future inputs, scores and choices."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.future_sensitivity import summarize
BASE=ROOT/'outputs/future_sensitivity_2026-11-16'
OUT=Path(__file__).parent/'evidence';OUT.mkdir(exist_ok=True)
freeze=json.loads((BASE/'freeze01.json').read_text())
assert all(sha256_file(BASE/'source01'/n)==h for n,h in freeze['source_sha256'].items())
assert all(sha256_file(BASE/'input'/n)==h for n,h in freeze['input_sha256'].items())
assert all(sha256_file(ROOT/n)==h for n,h in freeze['prior_result_sha256'].items())
assert all(sha256_file(ROOT/x['path'])==x['sha256'] for x in freeze['old_trace_lineage'])
ledger=json.loads((BASE/'input/score-inputs.json').read_text())
cached={};oldoutputs={}
for x in ledger:
    k=(x['origin'],x['plan'],x['repeat'])
    with np.load(BASE/'input/scores'/x['file'],allow_pickle=False) as z:cached[k]=z['input'];oldoutputs[k]=z['output']
scores=[];checks=[];jobs=[];sumseconds=0
for origin in (210,211,212,213):
    stage=BASE/'mirror'/f'e{origin}';d=json.loads((stage/'completed.json').read_text());assert d['status']=='completed'
    files=list(stage.glob('trace*.json'));assert len(files)==d['generation_calls']==(25 if origin in (210,211) else 24)
    for row in d['scores']:
        path=stage/row['trace_file'];tr=json.loads(path.with_name(path.stem.replace('call','trace')+'.json').read_text())
        assert sha256_file(path)==tr['sha256'] and tr['conditioning']==10 and tr['steps']==20
        key=(origin,row['plan'],row['repeat']);recipient=cached[key];donor=cached[origin,25-row['plan'],row['repeat']]
        # Independent construction rather than reuse of the worker intervention.
        expected=recipient.copy();c=row['condition']
        if c in ('swap_all','swap_proprio'):expected[:,:,6]=donor[:,:,6]
        if c in ('swap_all','swap_images'):expected[:,:,7:10]=donor[:,:,7:10]
        with np.load(path,allow_pickle=False) as z:
            before,after=z['input'],z['output']
            assert np.array_equal(before,expected) and np.array_equal(before[:,:,:10],after[:,:,:10])
            assert np.array_equal(before[:,:,:6],recipient[:,:,:6]) and np.array_equal(before[:,:,10:],recipient[:,:,10:])
            assert np.isfinite(after).all()
            value=float(np.clip((np.mean(after[0,:,10],dtype=np.float64)+1)/2,0,1))
            assert abs(value-row['value'])<=1e-6
            if c=='own':assert np.array_equal(after,oldoutputs[key])
        assert tr['seed']==row['value_seed']==[405,406,407][row['repeat']]
        checks.append({'origin':origin,'plan':row['plan'],'repeat':row['repeat'],'condition':c,'duplicate':row['duplicate'],
            'exact_input_reconstructed':True,'conditioned_frames_exact':True,'value_readout_error':abs(value-row['value'])})
    scores.extend(d['scores'])
    job=json.loads((BASE/'mirror/jobs'/f'fs01-e{origin}'/'result.json').read_text());assert job['state']=='succeeded'
    sumseconds+=job['elapsed_seconds'];jobs.append({'origin':origin,**job})
assert len(scores)==98 and sumseconds<=3600
result=summarize(scores)
keys=json.loads((ROOT/'outputs/fixed_action_forecast_2026-11-11/private-key.json').read_text())
utilities={(x['origin'],x['plan_steps']):x['successes'] for x in keys}
for o in result['origins']:
    for c in o['conditions'].values():c['cached_successes']=utilities[o['origin'],c['choice']]
    c=o['conditions'];aa=c['own']['mean_scores'][5];bb=c['own']['mean_scores'][20]
    ab=c['swap_all']['mean_scores'][5];ba=c['swap_all']['mean_scores'][20]
    o['crossed_table_effects']={'futureB_minusA_at_actionA':ab-aa,'futureB_minusA_at_actionB':bb-ba,
        'actionB_minusA_with_futureA':ba-aa,'actionB_minusA_with_futureB':bb-ab,
        'future_main_effect':((ab-aa)+(bb-ba))/2,'action_main_effect':((ba-aa)+(bb-ab))/2,
        'interaction':bb-ba-ab+aa}
result['aggregate']={}
for condition in result['origins'][0]['conditions']:
    chosen=[o['conditions'][condition] for o in result['origins']]
    result['aggregate'][condition]={'choices':[x['choice'] for x in chosen],
        'choice_changes_from_own':sum(o['conditions'][condition]['choice']!=o['conditions']['own']['choice'] for o in result['origins']),
        'seedwise_choice_changes_from_own':sum(a!=b for o in result['origins'] for a,b in zip(o['conditions'][condition]['seedwise_choices'],o['conditions']['own']['seedwise_choices'])),
        'cached_successes':sum(sum(x['cached_successes']) for x in chosen),'cached_continuations':12}
    if condition in ('swap_all','swap_images','swap_proprio'):
        deltas=[d for o in result['origins'] for e in o['effects'] if e['condition']==condition for d in e['deltas']]
        result['aggregate'][condition].update(score_deltas_nonzero=sum(d!=0 for d in deltas),score_deltas_above_1e_6=sum(abs(d)>1e-6 for d in deltas),
            mean_absolute_score_delta=float(np.mean(np.abs(deltas))),maximum_absolute_score_delta=max(map(abs,deltas)))
result['scores']=scores;result['audit']={'checks':checks,'verified_new_calls':98,'archive_exact_replays':24,'additional_exact_replays':2,
    'source_files':len(freeze['source_sha256']),'input_files':len(freeze['input_sha256']),'old_result_hashes_unchanged':len(freeze['prior_result_sha256']),
    'old_trace_lineage_unchanged':len(freeze['old_trace_lineage']),'gpu_job_seconds':sumseconds,'jobs':jobs}
closing=json.loads((BASE/'closing.json').read_text())
assert closing['status']=='completed' and closing['generation_calls']==98 and len(closing['jobs'])==6
assert closing['source_hashes_pass'] and closing['input_hashes_pass']
result['closing']=closing
result['audit']['owned_jobs_terminal']=6
result['audit']['preserved_coordinator_admission_failure']=True
result['causal_scope']='Intervention on conditional native value inputs, not the jointly generated policy action. Mismatched and hybrid futures are diagnostic inputs, not predictor improvements.'
(OUT/'final-report.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps(result['aggregate'],indent=2))
