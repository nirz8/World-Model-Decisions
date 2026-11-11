"""Fixed-action evaluation contract and origin-grouped decision accounting."""
import json
import math
from .comparison import paired_interval

ORIGINS=(210,211,212,213)
PLANS=(5,20)
FUTURE_STEPS=VALUE_STEPS=(1,20)
FUTURE_SEEDS=(305,306,307)
VALUE_SEEDS=(405,406,407)

def require_protocol(p):
    expected={'schema':'wmd.fixed-action-forecast.v1','origins':list(ORIGINS),'plan_steps':list(PLANS),
        'future_steps':[1,20],'value_steps':[1,20],'future_seeds':list(FUTURE_SEEDS),'value_seeds':list(VALUE_SEEDS),
        'proposal_seed':195,'decision_action_index':96,'forecast_action_index':128,'base_regenerations':10,
        'future_calls':48,'value_calls':96,'max_total_generation_calls':154,'gpu':2,'origin_timeout_seconds':1200,
        'max_total_gpu_job_seconds':4800,'cpu_timeout_seconds':300,'coordinator_timeout_seconds':5400,
        'new_simulator_trials':0,'new_states':0,'new_weights':0,'training':False,'visual_judge_calls':0,
        'value_current_action_mask':False,'conditional_action_frame_bit_equality_required':True,
        'conditional_future_frames_bit_equality_required_for_value':True}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Changed frozen evaluation contract')

def validate_public(pack):
    expected={'schema','cases'}
    if set(pack)!=expected or pack['schema']!='wmd.fixed-action-input.v1':raise ValueError('Unknown/private pack fields')
    if len(pack['cases'])!=8:raise ValueError('Wrong case inventory')
    addresses=set();ids=set()
    import re
    for c in pack['cases']:
        if set(c)!={'id','origin','plan_steps','observation','candidate','input_digest','candidate_digest'}:raise ValueError('Private case field')
        if not re.fullmatch('[0-9a-f]{24}',c['id']) or c['id'] in ids:raise ValueError('Invalid case identity')
        ids.add(c['id']);addresses.add((c['origin'],c['plan_steps']))
        for field in ('observation','candidate'):
            if not re.fullmatch('[A-Za-z0-9_-]{1,64}',c[field]):raise ValueError('Invalid public path')
        if any(not re.fullmatch('[0-9a-f]{64}',c[f]) for f in ('input_digest','candidate_digest')):raise ValueError('Invalid digest')
    if addresses!={(o,p) for o in ORIGINS for p in PLANS}:raise ValueError('Changed origin/plan panel')
    return pack

def repeated_vector_mean(frame,dimension=9):
    """Linear inverse of repeated-vector injection; ignore the incomplete tail."""
    import numpy as np
    flat=np.asarray(frame,dtype=np.float32).reshape(-1)
    if dimension<=0 or len(flat)<dimension or not np.isfinite(flat).all():raise ValueError('Invalid injected frame')
    return flat[:len(flat)//dimension*dimension].reshape(-1,dimension).mean(axis=0,dtype=np.float64).astype(np.float32)

def analyze_scores(records,keys):
    addresses={(k['origin'],k['plan_steps']):k for k in keys}
    if len(keys)!=8 or len(addresses)!=8:raise ValueError('Private inventory differs')
    expected={(o,p,f,v,r) for o in ORIGINS for p in PLANS for f in FUTURE_STEPS for v in VALUE_STEPS for r in range(3)}
    lookup={}
    for r in records:
        addr=(r['origin'],r['plan_steps'],r['future_steps'],r['value_steps'],r['repeat'])
        if addr in lookup or not math.isfinite(r['value']) or not 0<=r['value']<=1:raise ValueError('Duplicate/nonfinite score')
        lookup[addr]=r['value']
    if set(lookup)!=expected:raise ValueError('Incomplete fixed matrix; retain unknown rather than score it')
    means={(o,p):sum(addresses[o,p]['successes'])/3 for o in ORIGINS for p in PLANS}
    cells={}
    for f in FUTURE_STEPS:
        for v in VALUE_STEPS:
            origin_rows=[]
            for o in ORIGINS:
                scores={p:sum(lookup[o,p,f,v,r] for r in range(3))/3 for p in PLANS}
                selected=max(PLANS,key=scores.__getitem__)
                seed_choices=[max(PLANS,key=lambda p:lookup[o,p,f,v,r]) for r in range(3)]
                origin_rows.append({'origin':o,'mean_value_by_plan':scores,'selected':selected,
                    'value_margin_twenty_minus_five':scores[20]-scores[5],'selected_native_mean':means[o,selected],
                    'seedwise_selected':seed_choices,'seedwise_native_means':[means[o,p] for p in seed_choices],
                    'seed_agreement':len(set(seed_choices))==1})
            cells[f'f{f}-v{v}']={'future_steps':f,'value_steps':v,'origins':origin_rows,
                'native_mean':sum(x['selected_native_mean'] for x in origin_rows)/4,
                'seedwise_mean_native_utility':sum(sum(x['seedwise_native_means'])/3 for x in origin_rows)/4}
    contrasts=[]
    for a,b,kind in [('f1-v1','f20-v1','future'),('f1-v20','f20-v20','future'),('f1-v1','f1-v20','value'),('f20-v1','f20-v20','value')]:
        left,right=cells[a]['origins'],cells[b]['origins']
        changes=[{'origin':x['origin'],'before':x['selected'],'after':y['selected'],
                  'native_utility_delta':y['selected_native_mean']-x['selected_native_mean']}
                 for x,y in zip(left,right) if x['selected']!=y['selected']]
        contrast={'factor':kind,'first':a,'second':b,'selection_changes':changes,
            'native_utility_delta':cells[b]['native_mean']-cells[a]['native_mean'],
            'origin_grouped_interval':paired_interval([y['selected_native_mean']-x['selected_native_mean'] for x,y in zip(left,right)],773921)}
        contrasts.append(contrast)
    result={'cells':cells,'contrasts':contrasts,'origins':4,'utility_informative_origins':[o for o in ORIGINS if means[o,5]!=means[o,20]],
            'first_mean':sum(means[o,5] for o in ORIGINS)/4,'always_twenty_mean':sum(means[o,20] for o in ORIGINS)/4,
            'same_bank_ceiling':sum(max(means[o,p] for p in PLANS) for o in ORIGINS)/4,
            'uniform_mean':sum(means.values())/8,'native_utility_definition':'unchanged first native success by600 commands',
            'new_task_rollouts':0,'not_a_population_accuracy_estimate':True}
    return json.loads(json.dumps(result))
