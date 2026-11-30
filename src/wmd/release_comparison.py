"""Frozen release/future comparison semantics, independent of GPU runtimes."""
import hashlib
import math
ORIGINS=(218,219,220,221)
GRASPS=('body_target','handle_target')
PLANS=('open','hold')
FUTURE_STEPS=(1,20)
FUTURE_SEEDS=(305,306,307)
VALUE_SEEDS=(405,406,407)

def case_id(origin,grasp):
    if origin not in ORIGINS or grasp not in GRASPS:raise ValueError('Unknown case')
    return f'e{origin}-{grasp}'

def candidate_order(cid):
    return sorted(PLANS,key=lambda p:hashlib.sha256((cid+':'+p).encode()).hexdigest())

def desired_actions(plan):
    if plan not in PLANS:raise ValueError('Unknown decision')
    return [[0.]*6+[-1. if plan=='open' else 1.] for _ in range(32)]

def tail_actions(outward,frame):
    """184 literal commands shared between branches; no feedback or object input."""
    if len(outward)!=3 or abs(outward[2])>1e-12 or abs(sum(x*x for x in outward)-1)>1e-10:raise ValueError('Invalid outward vector')
    if len(frame)!=3 or any(len(row)!=3 for row in frame):raise ValueError('Invalid controller rotation')
    if any(not math.isfinite(x) for row in frame for x in row):raise ValueError('Nonfinite frame')
    if max(abs(sum(frame[k][i]*frame[k][j] for k in range(3))-(i==j)) for i in range(3) for j in range(3))>1e-10:raise ValueError('Nonorthogonal frame')
    def command(world):return [sum(frame[j][i]*world[j] for j in range(3))/.05 for i in range(3)]+[0.]*4
    return [command([0.,0.,.0015]) for _ in range(32)]+[command([.004*x for x in outward]) for _ in range(80)]+[[0.]*7 for _ in range(72)]

def gap(proprio):
    if len(proprio)!=9 or not all(math.isfinite(x) for x in proprio):raise ValueError('Invalid legal proprioception')
    return float(proprio[0]-proprio[1])

def choose(scores,order):
    if set(scores)!=set(PLANS) or set(order)!=set(PLANS) or not all(math.isfinite(v) for v in scores.values()):raise ValueError('Invalid scores')
    return max(order,key=lambda p:scores[p])

def slots():
    rows=[{'origin':o,'grasp':g,'plan':p,'repeat':0} for o in ORIGINS for g in GRASPS for p in PLANS]
    return rows+[{'origin':218,'grasp':'body_target','plan':'open','repeat':1},{'origin':221,'grasp':'handle_target','plan':'hold','repeat':1}]

def require_protocol(p):
    fixed={'schema':'wmd.release-comparison.v1','origins':list(ORIGINS),'grasps':list(GRASPS),'plans':list(PLANS),
           'decision_action_index':384,'forecast_action_index':416,'decision_commands':32,'shared_followup_commands':184,
           'max_episode_actions':600,'control_hz':20,'simulator_jobs_maximum':18,'simulator_timeout_seconds':240,
           'future_steps':list(FUTURE_STEPS),'future_seeds':list(FUTURE_SEEDS),'value_seeds':list(VALUE_SEEDS),'value_steps':20,
           'generation_calls_maximum':346,'prepare_calls_maximum':202,'post_calls_maximum':144,'model_jobs_maximum':8,
           'model_job_timeout_seconds':1500,'cpu_job_timeout_seconds':300,'coordinator_timeout_seconds':10800,
           'model_gpus':[2,3],'simulator_gpu':1,'new_states':0,'new_weights':0,'training':False,'visual_judge_calls':0,
           'retries_or_replacements':0,'literal_identical_followup_arrays':True,'action_roundtrip_atol':1e-6}
    if any(p.get(k)!=v for k,v in fixed.items()):raise ValueError('Changed comparison allocation')

def gpu_for_origin(origin):return 2+(origin%2)

def write_actions(path,actions):
    """Write portable float64 NumPy data without a host NumPy dependency."""
    import struct
    import zipfile
    if not actions or any(len(row)!=7 or not all(math.isfinite(x) for x in row) for row in actions):raise ValueError('Invalid action array')
    header=repr({'descr':'<f8','fortran_order':False,'shape':(len(actions),7)}).encode('ascii')
    header+=b' '*((-(10+len(header)+1))%64)+b'\n'
    content=b'\x93NUMPY\x01\x00'+struct.pack('<H',len(header))+header+struct.pack('<'+'d'*(len(actions)*7),*(x for row in actions for x in row))
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('actions.npy',content)
