"""Prospective four-origin bank and matched future-evidence accounting."""
import math
from .core import digest
from .comparison import paired_interval
ORIGINS=(218,219,220,221)
PLANS=(5,20)
STREAMS=(195,196,197)
EVIDENCE=('native_prediction','reencoded_prediction','actual_endpoint_oracle')
def require_protocol(p):
    required={'schema':'wmd.independent-cases.v1','origins':list(ORIGINS),'plan_steps':list(PLANS),
       'continuation_seeds':list(STREAMS),'decision_action_index':96,'forecast_action_index':128,
       'proposal_seed':195,'primary_trials_maximum':24,'collection_queries_maximum':752,
       'evaluation_generation_calls_maximum':104,'setup_generation_calls_maximum':1,'total_generation_calls_maximum':857,
       'future_steps':1,'future_seeds':[305,306,307],'value_steps':20,'value_seeds':[405,406,407],
       'evidence_conditions':list(EVIDENCE),'training':False,'new_weights':0,'visual_judge_calls':0,
       'retry_or_replacement_allocated':False,'oracle_outcome_labels':False,'oracle_privileged_object_state':False}
    if any(p.get(k)!=v for k,v in required.items()):raise ValueError('Changed prospective independent-case contract')
def slots():
    return [{'origin':o,'plan_steps':p,'repeat':r,'continuation_seed':s,'success':None,'completed':False,'valid_start':False,'status':'not_started'}
            for o in ORIGINS for p in PLANS for r,s in enumerate(STREAMS)]
def validate_prefix(p,origin):
    a=p['actions']
    if origin not in ORIGINS or p['origin']!=origin or p['decision_action_index']!=96 or len(a)!=96 or digest(a)!=p['actions_sha256']:
        raise ValueError('Prefix identity differs')
    if any(len(x)!=7 or any(type(v) not in (int,float) or not math.isfinite(v) for v in x) for x in a):raise ValueError('Invalid prefix action')
    return a
def summarize(rows,origins,scores=None):
    out={'new_trials_planned':24,'known_successes':sum(x['success'] is True for x in rows),
         'known_failures':sum(x['success'] is False for x in rows),'unknown':sum(x['success'] is None for x in rows),
         'origins':{},'independent_new_origins':4,'primary_panel_complete':False}
    means={}
    for o in ORIGINS:
        rr=[x for x in rows if x['origin']==o]
        if not origins.get(str(o),{}).get('eligible',False):
            out['origins'][str(o)]={'eligible':False,'reason':origins.get(str(o),{}).get('reason','not_collected')};continue
        if len(rr)!=6 or not all(x['valid_start'] and x['completed'] and type(x['success']) is bool for x in rr):
            out['origins'][str(o)]={'eligible':True,'complete':False};continue
        m={p:sum(x['success'] for x in rr if x['plan_steps']==p)/3 for p in PLANS};means[o]=m
        joint=max(PLANS,key=lambda p:origins[str(o)]['plans'][str(p)]['manifest']['value'])
        out['origins'][str(o)]={'eligible':True,'complete':True,'candidate_means':m,'joint_selected':joint,'joint_mean':m[joint],
             'outcomes':{p:[next(x['success'] for x in rr if x['plan_steps']==p and x['continuation_seed']==s) for s in STREAMS] for p in PLANS}}
    if len(means)==4:
        out.update(primary_panel_complete=True,first_mean=sum(m[5] for m in means.values())/4,
             always_twenty_mean=sum(m[20] for m in means.values())/4,uniform_mean=sum(sum(m.values())/2 for m in means.values())/4,
             bank_ceiling=sum(max(m.values()) for m in means.values())/4,
             joint_mean=sum(out['origins'][str(o)]['joint_mean'] for o in ORIGINS)/4,
             utility_informative_origins=[o for o,m in means.items() if m[5]!=m[20]])
    if scores is not None:
        lookup={}
        for x in scores:
            addr=(x['origin'],x['plan_steps'],x['evidence'],x['repeat'])
            if addr in lookup or not math.isfinite(x['value']) or not 0<=x['value']<=1:raise ValueError('Duplicate/nonfinite evidence score')
            lookup[addr]=x['value']
        eligible=[o for o in ORIGINS if o in means and all((o,p,e,r) in lookup for p in PLANS for e in EVIDENCE for r in range(3))]
        cells={}
        for e in EVIDENCE:
            panel=[]
            for o in eligible:
                vals={p:sum(lookup[o,p,e,r] for r in range(3))/3 for p in PLANS};chosen=max(PLANS,key=vals.__getitem__)
                seed_choices=[max(PLANS,key=lambda p:lookup[o,p,e,r]) for r in range(3)]
                panel.append({'origin':o,'mean_value_by_plan':vals,'selected':chosen,'native_mean':means[o][chosen],
                              'seedwise_selected':seed_choices,'seedwise_native_mean':sum(means[o][p] for p in seed_choices)/3})
            cells[e]={'origins':panel,'native_mean':sum(x['native_mean'] for x in panel)/len(panel) if panel else None}
        out['evidence_cells']=cells;out['nominal_evidence_eligible_origins']=eligible
        contrasts=[]
        for left,right in [('native_prediction','reencoded_prediction'),('reencoded_prediction','actual_endpoint_oracle')]:
            a,b=cells[left]['origins'],cells[right]['origins'];d=[y['native_mean']-x['native_mean'] for x,y in zip(a,b)]
            contrasts.append({'first':left,'second':right,'paired_native_utility':paired_interval(d,838212),
                 'choice_changes':[{'origin':x['origin'],'before':x['selected'],'after':y['selected'],'utility_delta':y['native_mean']-x['native_mean']} for x,y in zip(a,b) if x['selected']!=y['selected']]})
        out['contrasts']=contrasts
    return out
