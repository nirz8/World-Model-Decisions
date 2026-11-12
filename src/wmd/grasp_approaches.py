"""Frozen development-bank grasp interventions and fixed-evidence accounting."""
import math
from .core import digest
from .independent_cases import validate_prefix
from .comparison import paired_interval
ORIGINS=(218,219,220,221)
PLANS=('base','late4','side_minus','side_plus')
NEW_PLANS=PLANS[1:]
STREAMS=(195,196,197)
EVIDENCE=('native_prediction','reencoded_prediction','actual_endpoint_oracle')
def require_protocol(p):
    expected={'schema':'wmd.grasp-approaches.v1','origins':list(ORIGINS),'plans':list(PLANS),
        'continuation_seeds':list(STREAMS),'delay_commands':4,'lateral_commands':8,'lateral_bias':.08,
        'new_task_trials_maximum':36,'baseline_endpoint_controls':4,'collection_calls_maximum':1080,
        'prepare_calls_maximum':100,'post_calls_maximum':96,'generation_calls_maximum':1276,
        'future_seeds':[305,306,307],'value_seeds':[405,406,407],'future_steps':1,'value_steps':20,
        'max_episode_actions':600,'decision_action_index':96,'forecast_action_index':128,
        'training':False,'new_weights':0,'visual_judge_calls':0,'retry_or_replacement_allocated':False}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Changed grasp comparison contract')
def edit_actions(actions,plan):
    import numpy as np
    a=np.asarray(actions,dtype=np.float64)
    if a.shape!=(32,7) or not np.isfinite(a).all() or plan not in PLANS:raise ValueError('Invalid intervention input')
    b=a.copy()
    if plan!='base':
        b[:4,6]=-1.;b[4:,6]=a[:-4,6]
    if plan in ('side_minus','side_plus'):b[:8,1]+=-.08 if plan=='side_minus' else .08
    return b
def action_normalization(actions,stats):
    import numpy as np
    lo,hi=np.asarray(stats['actions_min']),np.asarray(stats['actions_max'])
    if lo.shape!=(7,) or hi.shape!=(7,) or not np.all(hi>lo):raise ValueError('Invalid action statistics')
    out=(2*((np.asarray(actions)-lo)/(hi-lo))-1).astype(np.float32)
    if not np.isfinite(out).all() or abs(out).max()>1.5:raise ValueError('Intervention outside frozen normalized bound')
    return out
def slots():
    return [{'origin':o,'plan':p,'repeat':r,'continuation_seed':s,'success':None,'completed':False,'valid_start':False,'status':'not_started'}
            for o in ORIGINS for p in NEW_PLANS for r,s in enumerate(STREAMS)]
def summarize(rows,baseline,scores=None):
    all_rows=[*rows,*baseline];panel={}
    for o in ORIGINS:
        rr=[x for x in all_rows if x['origin']==o]
        if len(rr)!=12 or not all(x['completed'] and x['valid_start'] and type(x['success']) is bool for x in rr):continue
        means={p:sum(x['success'] for x in rr if x['plan']==p)/3 for p in PLANS}
        if any(len([x for x in rr if x['plan']==p])!=3 for p in PLANS):raise ValueError('Missing or duplicate slots')
        panel[str(o)]={'means':means,'outcomes':{p:[next(x['success'] for x in rr if x['plan']==p and x['continuation_seed']==s) for s in STREAMS] for p in PLANS}}
    out={'new_trials':len(rows),'new_successes':sum(x['success'] is True for x in rows),'new_failures':sum(x['success'] is False for x in rows),
        'new_unknown':sum(x['success'] is None for x in rows),'baseline_trials_reused':len(baseline),'origins':panel,'complete':len(panel)==4}
    if len(panel)==4:
        out.update(fixed_plan_means={p:sum(v['means'][p] for v in panel.values())/4 for p in PLANS},
            uniform_mean=sum(sum(v['means'].values())/4 for v in panel.values())/4,
            bank_ceiling=sum(max(v['means'].values()) for v in panel.values())/4,
            informative_origins=[int(o) for o,v in panel.items() if len(set(v['means'].values()))>1])
    if scores is not None:
        lookup={}
        for x in scores:
            address=x['origin'],x['plan'],x['evidence'],x['repeat']
            if address in lookup or not math.isfinite(x['value']) or not 0<=x['value']<=1:raise ValueError('Invalid score')
            lookup[address]=x['value']
        eligible=[o for o in ORIGINS if str(o) in panel and all((o,p,e,r) in lookup for p in PLANS for e in EVIDENCE for r in range(3))]
        cells={}
        for e in EVIDENCE:
            choices=[]
            for o in eligible:
                values={p:sum(lookup[o,p,e,r] for r in range(3))/3 for p in PLANS};choice=max(PLANS,key=values.__getitem__)
                choices.append({'origin':o,'values':values,'chosen':choice,'native_mean':panel[str(o)]['means'][choice],
                    'seedwise_choices':[max(PLANS,key=lambda p:lookup[o,p,e,r]) for r in range(3)]})
            cells[e]={'choices':choices,'native_mean':sum(x['native_mean'] for x in choices)/len(choices) if choices else None}
        out.update(evidence_cells=cells,evidence_origins=eligible,contrasts=[])
        for a,b in zip(EVIDENCE,EVIDENCE[1:]):
            aa,bb=cells[a]['choices'],cells[b]['choices'];d=[y['native_mean']-x['native_mean'] for x,y in zip(aa,bb)]
            out['contrasts'].append({'before':a,'after':b,'paired_native_utility':paired_interval(d,838212),'changed_choices':[{'origin':x['origin'],'before':x['chosen'],'after':y['chosen'],'utility_delta':y['native_mean']-x['native_mean']} for x,y in zip(aa,bb) if x['chosen']!=y['chosen']]})
    return out
