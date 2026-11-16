"""Eight prospectively fixed varied starts and common physical decision controls."""
import math
PLANS=('here','lower15','inward30')
ORIGINS=tuple(range(222,230))

def require_protocol(p):
    expected={'schema':'wmd.mug-release-varied.v1','plans':list(PLANS),'prefix_commands':384,'archived_reach_commands':96,
       'grasp_commands':96,'carry_commands':192,'decision_commands':32,'held_commands':16,'open_commands':16,
       'forecast_commands':64,'max_episode_actions':600,'command_cap':.3,'simulator_jobs_maximum':34,'prefix_jobs':8,
       'primary_branch_jobs':24,'per_job_timeout_seconds':240,'coordinator_timeout_seconds':10500,'model_calls':0,
       'training':False,'new_weights':0,'visual_judge_calls':0,'retries_or_replacements':0,
       'physics_max_abs_tolerance':1e-10,'development_start_rgb_max_abs':1,'development_start_rgb_max_changed_channels':300}
    if any(p.get(k)!=v for k,v in expected.items()) or [c['origin'] for c in p['cases']]!=list(ORIGINS):raise ValueError('Changed varied screen')
    if len({(c['grasp'],c['radial_offset_m'],c['height_offset_m']) for c in p['cases']})!=8:raise ValueError('Unbalanced cases')

def case(p,origin):
    if origin not in ORIGINS:raise ValueError('Unallocated origin')
    return next(x for x in p['cases'] if x['origin']==origin)

def decision_delta(plan,outward):
    if plan not in PLANS:raise ValueError('Unallocated candidate')
    return [0.,0.,0.] if plan=='here' else [0.,0.,-.015] if plan=='lower15' else [-.030*x for x in outward]

def geometry_score(obj,target):
    return -(math.hypot(obj[0]-target[0],obj[1]-target[1])/.04+abs(obj[2]-target[2])/.10)

def held_precondition(rows):
    if len(rows)<385:return {'pass':False,'reason':'384 decision unavailable'}
    lift=rows[192]['object_position'][2]-rows[108]['object_position'][2]
    first=sum(t['both_finger_contact_proxy'] for t in rows[185:193]);last=sum(t['both_finger_contact_proxy'] for t in rows[377:385])
    return {'pass':lift>=.020 and first>=4 and last>=4,'lift_m':lift,'contacts_at192':first,'contacts_at384':last}
