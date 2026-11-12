"""Finite full-task continuation of already frozen geometry grasp arrays."""
from .comparison import paired_interval
ORIGINS=(218,219,220,221)
PLANS=('base_hold','body_target','handle_target')
STREAMS=(195,196,197)

def require_protocol(p):
    expected={'schema':'wmd.grasp-completion.v1','origins':list(ORIGINS),'plans':list(PLANS),
              'continuation_seeds':list(STREAMS),'prefix_commands':96,'recorded_grasp_commands':96,
              'handoff_action_index':192,'max_episode_actions':600,'continuation_execution_steps':16,
              'continuation_denoising_steps':5,'new_task_trials_maximum':36,'cached_original_trials':12,
              'model_queries_total_maximum':936,'model_queries_per_phase_maximum':78,
              'new_states':0,'new_weights':0,'training':False,'visual_judge_calls':0,'retries_or_replacements':0}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Changed grasp completion allocation')

def slots():
    return [{'origin':o,'plan':p,'repeat':k,'continuation_seed':s,'status':'not_started',
             'completed':False,'success':None,'valid_start':False}
            for o in ORIGINS for p in PLANS for k,s in enumerate(STREAMS)]

def continuation_steps(count):
    if type(count) is not int or count not in range(192,600,16):raise ValueError('Invalid continuation boundary')
    return min(16,600-count)

def validate_command(cmd,count,digest):
    if set(cmd)!={'kind','candidate','candidate_input_digest','current_input_digest','steps'} or cmd['kind']!='step':
        raise ValueError('Unexpected continuation request')
    if cmd['candidate_input_digest']!=digest or cmd['current_input_digest']!=digest or cmd['steps']!=continuation_steps(count):
        raise ValueError('Unmatched continuation actions/input/horizon')
    return cmd['steps']

def summarize(rows,baseline):
    valid=lambda x:x.get('completed') and x.get('valid_start') and type(x.get('success')) is bool
    out={'new_trials':len(rows),'new_successes':sum(x['success'] is True for x in rows),
         'new_failures':sum(x['success'] is False for x in rows),'new_unknown':sum(x['success'] is None for x in rows),
         'baseline_trials_reused':len(baseline),'origins':{},'contrasts':[]}
    all_rows=[*rows,*[{**x,'plan':'original'} for x in baseline]]
    names=('original',*PLANS)
    for o in ORIGINS:
        rr=[x for x in all_rows if x['origin']==o]
        if len(rr)!=12 or not all(valid(x) for x in rr):continue
        outcomes={p:[next(x['success'] for x in rr if x['plan']==p and x['continuation_seed']==s) for s in STREAMS] for p in names}
        out['origins'][str(o)]={'outcomes':outcomes,'means':{p:sum(v)/3 for p,v in outcomes.items()}}
    out['complete']=len(out['origins'])==4
    if out['complete']:
        out['fixed_plan_successes']={p:sum(sum(v['outcomes'][p]) for v in out['origins'].values()) for p in names}
        for p in PLANS[1:]:
            for reference in ('original','base_hold'):
                pairs=[(a,b) for v in out['origins'].values() for a,b in zip(v['outcomes'][reference],v['outcomes'][p])]
                delta=[v['means'][p]-v['means'][reference] for v in out['origins'].values()]
                out['contrasts'].append({'plan':p,'reference':reference,'wins':sum(b and not a for a,b in pairs),
                        'losses':sum(a and not b for a,b in pairs),'ties':sum(a==b for a,b in pairs),
                        'origin_clustered_paired_difference':paired_interval(delta,838312)})
    return out
