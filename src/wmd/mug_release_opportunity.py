"""Finite physical opportunity screen; no learned model or outcome-based tuning."""
import math

ORIGINS=(218,219,220,221)
GRASPS=('body_target','handle_target')
PLANS=('here','lower15','inward30')

def case_id(origin,grasp):
    if origin not in ORIGINS or grasp not in GRASPS:raise ValueError('Unknown development state')
    return f'e{origin}-{grasp}'

def require_protocol(p):
    fields={'schema':'wmd.mug-release-opportunity.v1','origins':list(ORIGINS),'grasps':list(GRASPS),
        'plans':list(PLANS),'decision_action_index':384,'forecast_action_index':416,
        'decision_commands':32,'held_motion_commands':16,'open_commands':16,'shared_followup_commands':184,
        'max_episode_actions':600,'control_hz':20,'simulator_jobs_maximum':26,'per_job_timeout_seconds':240,
        'coordinator_timeout_seconds':7200,'new_origins':0,'model_calls':0,'training':False,
        'new_weights':0,'visual_judge_calls':0,'reference_storage_maximum_bytes':1073741824,
        'output_storage_maximum_bytes':2147483648,'development_start_rgb_max_abs':1,
        'development_start_rgb_max_changed_channels':300,'physics_max_abs_tolerance':1e-10}
    if any(p.get(k)!=v for k,v in fields.items()):raise ValueError('Changed opportunity pilot')

def world_command(vector,frame,grip):
    if len(vector)!=3 or len(frame)!=3 or any(len(r)!=3 for r in frame):raise ValueError('Invalid geometry')
    if not all(math.isfinite(x) for x in vector) or not all(math.isfinite(x) for row in frame for x in row):raise ValueError('Nonfinite geometry')
    if max(abs(sum(frame[k][i]*frame[k][j] for k in range(3))-(i==j)) for i in range(3) for j in range(3))>1e-10:raise ValueError('Nonorthogonal controller frame')
    return [sum(frame[j][i]*vector[j] for j in range(3))/.05 for i in range(3)]+[0.,0.,0.,float(grip)]

def action_arrays(plan,outward,frame):
    if plan not in PLANS or abs(outward[2])>1e-12 or abs(sum(x*x for x in outward)-1)>1e-10:raise ValueError('Invalid plan/outward')
    delta=([0.,0.,0.] if plan=='here' else [0.,0.,-.015/16] if plan=='lower15' else [-.030*x/16 for x in outward])
    decision=[world_command(delta,frame,1.) for _ in range(16)]+[[0.]*6+[-1.] for _ in range(16)]
    tail=[world_command([0.,0.,.0015],frame,0.) for _ in range(32)]+[world_command([.004*x for x in outward],frame,0.) for _ in range(80)]+[[0.]*7 for _ in range(72)]
    return decision,tail

def slots(origin):
    if origin not in ORIGINS:raise ValueError('Unknown origin')
    rows=[{'origin':origin,'grasp':g,'plan':p,'repeat':0} for g in GRASPS for p in PLANS]
    if origin==218:rows.append({'origin':218,'grasp':'body_target','plan':'here','repeat':1})
    if origin==221:rows.append({'origin':221,'grasp':'handle_target','plan':'lower15','repeat':1})
    return rows
