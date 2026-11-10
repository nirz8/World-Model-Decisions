"""Read-only comparison with the earlier ordinary-feedback trajectories."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_plan_evidence import image_delta,lines,read
from wmd.observation_bundle import read_bundle
from wmd.pilot_exchange import publish


def main():
    import numpy as np
    current=ROOT/'outputs/coffee_plan_followup_2026-11-09/grasp-01/mirror'
    prior=ROOT/'outputs/coffee_followup_2026-11-09/coffee-01/mirror'
    report=read(ROOT/'outputs/coffee_plan_final_2026-11-09/grasp-01/completed-comparison.json')
    assert report['analysis']['arrays_independently_checked']
    result=read(current/'grasp-01/result.json');old_result=read(prior/'coffee-01/result.json');rows=[]
    for o in [210,211,212,213]:
        new=next(r for r in result['branches'] if r['origin']==o and r['arm']=='feedback16' and r['continuation_seed']==195)
        old=next(r for r in old_result['episodes'] if r['environment_seed']==o)
        old_base,new_base=prior/'artifacts'/old['sim_job'],current/'artifacts'/new['sim_job']
        old_e,new_e=read(old_base/'episode.json'),read(new_base/'episode.json')
        old_boundaries={c['total_actions']:c['observation'] for c in old_e['chunks']};changed=[];checked=0
        for c in new_e['chunks']:
            n=c['total_actions']
            if n not in old_boundaries:continue
            a,_=read_bundle(prior/'coffee-01/observations'/old_boundaries[n]);b,_=read_bundle(current/'grasp-01/observations'/c['observation'])
            delta=image_delta(a,b);checked+=1
            if delta['changed_channels'] or not delta['proprio_exact']:changed.append({'boundary':n,**delta})
        a=np.array([s['actual_action'] for s in lines(old_base/'steps.jsonl')]);b=np.array([s['actual_action'] for s in lines(new_base/'steps.jsonl')])
        difference=np.abs(a[:min(len(a),len(b))]-b[:min(len(a),len(b))]);mask=np.any(difference!=0,axis=1)
        rows.append({'origin':o,'original_success':old['success'],'current_success':new['success'],
            'original_actions':len(a),'current_actions':len(b),'shared_postdecision_boundaries_checked':checked,
            'first_raw_observation_difference':changed[0] if changed else None,'all_changed_raw_boundaries':changed,
            'first_changed_actual_command':int(np.flatnonzero(mask)[0])+1 if mask.any() else None,
            'changed_actual_command_rows':int(mask.sum()),'coordinatewise_max_actual_command_difference':difference.max(axis=0).tolist(),
            'interpretation':'Observed differences, not a controlled perturbation experiment. Model-preprocessed inputs were not retained; cause and native equivalence remain unresolved.'})
    evidence={'status':'completed_read_only_sensitivity_audit','comparison_result_sha256':sha256_file(current/'grasp-01/result.json'),
              'prior_result_sha256':sha256_file(prior/'coffee-01/result.json'),'rows':rows,'new_model_queries_or_rollouts':0}
    publish(ROOT/'diagnostics/coffee_plan_comparison_2026-11-09/evidence/control-source-sensitivity.json',evidence)
    for row in rows:print(json.dumps({k:v for k,v in row.items() if k!='all_changed_raw_boundaries'}))


if __name__=='__main__':main()
