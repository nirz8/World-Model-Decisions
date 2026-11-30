"""Audit model traces and measure within-origin choice changes using archived outcomes."""
import hashlib
import json
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
ROOT = D.parents[1]
B = ROOT/'outputs/wrong_choice_2026-11-22'
def read(path): return json.loads(path.read_text())
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def report(name, file='final-report.json'): return read(ROOT/'diagnostics'/name/'evidence'/file)

def screen():
    microwave=read(ROOT/'outputs/comparison_followup_2026-11-05/collection-01/analysis-after-block3.json')['origins']
    contact=report('contact_decisions_2026-11-08','completed-pilot-audit.json')['origins']
    three=report('coffee_plan_comparison_2026-11-09','completed-comparison.json')['analysis']['summary']['origins']
    pair=report('coffee_sampling_2026-11-11')['summary']['origins']
    independent=report('independent_cases_2026-11-11')['decision']['origins']
    grasps=report('grasp_approaches_2026-11-12')['decision']['origins']
    screen_rows=[]
    for family,bank in [('microwave-initial',microwave),('microwave-contact',contact),('grasp-3',three),('grasp-2',pair),('independent-2',independent),('grasp-4',grasps)]:
        for origin,record in bank.items():
            rates=record.get('candidate_means',record.get('means'))
            choice=record.get('native_selected',record.get('joint_selected'))
            screen_rows.append(dict(family=family,origin=origin,success_rates=rates,
                                    original_joint_choice=choice,informative=max(rates.values())>min(rates.values()),
                                    original_joint_wrong=choice is not None and rates[str(choice)]<max(rates.values())))
    fixed=report('fixed_action_forecast_2026-11-11')['decision']['cells']
    wrong_repeats=[]
    for name,cell in fixed.items():
        for row in cell['origins']:
            rates=pair[str(row['origin'])]['candidate_means']
            assert rates[str(row['selected'])]==max(rates.values())
            for i,plan in enumerate(row['seedwise_selected']):
                if rates[str(plan)]<max(rates.values()):wrong_repeats.append(dict(setting=name,origin=row['origin'],value_seed=405+i,chosen=plan))
    return screen_rows,wrong_repeats,pair['210']['candidate_outcomes'],three['210']['candidate_outcomes']

def analyze():
    rows,errors,pair,three=screen()
    outcomes={'195':sum(three['195']),'196':sum(three['196']),'197':sum(three['197']),'twenty':sum(pair['20'])}
    assert three['195']==pair['5'] and outcomes=={'195':1,'196':0,'197':0,'twenty':3}
    inputs=B/'input'
    ledgers=[(B,read(B/'freeze.json')),(ROOT,read(B/'lineage.json'))]
    for root,files in ledgers:
        assert all(digest(root/n)==h for n,h in files.items())
    result=B/'result'
    scores=read(result/'completed.json')
    table={(s['key'],s['forecast'],s['seed'],s['condition']):s for s in scores}
    conditions=['native','bridge','actual'];evidence=[];summaries=[];archive_matches=0
    for forecast,keys in [(1,['195','twenty']),(20,['195','twenty']),('joint',['195','196','197'])]:
        choices={};means={};within=[]
        for seed in [405,406,407]:
            for key in keys:
                triplet=[table[key,forecast,seed,c] for c in conditions]
                z=[np.load(result/(s['tag']+'.npz')) for s in triplet]
                try:
                    native=z[0]['input']
                    for s,trace in zip(triplet,z):
                        before,after=trace['input'],trace['output']
                        np.testing.assert_array_equal(before[:,:,:6],native[:,:,:6]);np.testing.assert_array_equal(before[:,:,10:],native[:,:,10:])
                        np.testing.assert_array_equal(after[:,:,:10],before[:,:,:10])
                        assert abs((after[0,:,10].mean(dtype=float)+1)/2-s['value'])<1e-6
                        assert np.isfinite(after).all()
                    if forecast!='joint':
                        tag=triplet[0]['tag'].removesuffix('-native')
                        with np.load(inputs/(tag+'-score.npz')) as saved:
                            np.testing.assert_array_equal(z[0]['output'],saved['output']);np.testing.assert_array_equal(native,saved['input'])
                        archive_matches+=1
                    evidence.append(dict(key=key,forecast=forecast,seed=seed,
                        image_error_before=triplet[1]['image_mae'],image_error_after=triplet[2]['image_mae'],
                        hand_error_before_mm=triplet[1]['hand_error_mm'],hand_error_after_mm=triplet[2]['hand_error_mm']))
                finally:
                    for trace in z:trace.close()
            for c in conditions:
                values={k:table[k,forecast,seed,c]['value'] for k in keys}
                choices.setdefault(c,[]).append(max(keys,key=values.get))
        for c in conditions:
            values={k:float(np.mean([table[k,forecast,s,c]['value'] for s in [405,406,407]])) for k in keys}
            means[c]=dict(scores=values,choice=max(keys,key=values.get))
        for i,seed in enumerate([405,406,407]):
            paths=[choices[c][i] for c in conditions]
            success=[outcomes[key] for key in paths];best=max(outcomes[k] for k in keys)
            within.append(dict(seed=seed,choices=paths,success_counts=success,
                strict_fix=success[0]<best and success[1]<best and success[2]==best,
                fixed_by_encoding=success[0]<best and success[1]==best,
                harmed_by_actual=success[2]<success[1]))
        summaries.append(dict(forecast=forecast,conditional_value_steps=5 if forecast=='joint' else 1,per_seed=within,means=means))
    assert len(table)==len(scores)==63 and archive_matches==12
    return dict(search=rows,archived_single_readout_errors=errors,archived_three_plan_joint_scores={k:read(inputs/k/'manifest.json')['value'] for k in three},
         primary_outcomes_out_of_three=outcomes,conditions=conditions,rankings=summaries,accuracy=evidence,scores=scores,
         exact_archived_value_replays=archive_matches,conditional_calls=len(table),unique_error_origins=1,new_task_trials=0)

if __name__=='__main__':
    results=analyze()
    (D/'results.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
    print(json.dumps(results['rankings'],indent=2))
