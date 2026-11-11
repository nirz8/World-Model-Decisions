"""Bounded sampling contrast and decision-level outcome accounting, no GPU imports."""
from .comparison import choose, paired_interval, summarize_origin

ORIGINS=(210,211,212,213)
STREAMS=(195,196,197)

def legal_delta(before,after):
    """Compare pinned small NPZs on the stdlib-only coordinator host."""
    import ast
    import struct
    import zipfile
    from .observation_bundle import IMAGES,KEYS
    def arrays(path):
        result={}
        with zipfile.ZipFile(path) as z:
            if set(z.namelist())!={k+'.npy' for k in KEYS}:raise ValueError('Unexpected legal arrays')
            for k in KEYS:
                raw=z.read(k+'.npy');assert raw[:6]==b'\x93NUMPY'
                version=raw[6:8];assert version in (b'\x01\x00',b'\x02\x00')
                width=2 if version[0]==1 else 4
                size=struct.unpack('<H' if width==2 else '<I',raw[8:8+width])[0]
                header=ast.literal_eval(raw[8+width:8+width+size].decode('latin1'))
                assert not header['fortran_order'] and header['descr'] in ('|u1','<f8','<f4')
                data=raw[8+width+size:]
                if k in IMAGES:assert header['shape']==(224,224,3) and header['descr']=='|u1' and len(data)==224*224*3
                result[k]=(header,data)
        return result
    a,b=arrays(before),arrays(after);maximum=changed=0
    for k in IMAGES:
        for x,y in zip(a[k][1],b[k][1]):
            d=abs(x-y);maximum=max(maximum,d);changed+=d!=0
    return {'max_abs':maximum,'changed_channels':changed,
            'proprio_exact':all(a[k]==b[k] for k in KEYS if k not in IMAGES),
            'views_distinct':all(b[x][1]!=b[y][1] for i,x in enumerate(IMAGES) for y in IMAGES[i+1:])}

def require_protocol(p):
    expected={'schema_version':'wmd.coffee-sampling.v1','task':'CoffeeSetupMug','layout':1,'style':1,
        'environment_seeds':list(ORIGINS),'decision_action_index':96,'proposal_seed':195,
        'baseline_denoising_steps':5,'alternative_denoising_steps':20,'continuation_denoising_steps':5,
        'continuation_seeds':list(STREAMS),'candidate_execution_steps':32,'continuation_execution_steps':16,
        'max_episode_actions':600,'primary_new_branches_maximum':12,'cached_baseline_branches':12,
        'endpoint_only_technical_replays':4,'new_candidates_maximum':4,'exact_default_regeneration_checks':4,
        'model_queries_total_maximum':368,'model_queries_per_phase_maximum':100,'coordinator_timeout_seconds':9000,
        'retries_or_replacements':0,'new_states':0,'visual_judge_calls':0,
        'development_start_rgb_max_abs':1,'development_start_rgb_max_changed_channels':300,
        'physics_max_abs_tolerance':1e-10}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Frozen sampling comparison changed')

def slots():
    return [{'origin':o,'plan_steps':20,'candidate_seed':195,'continuation_seed':s,'repeat':r,
             'valid_start':False,'completed':False,'success':None,'status':'not_started'}
            for o in ORIGINS for r,s in enumerate(STREAMS)]

def summarize(rows, baseline, values):
    import json
    if len(rows)!=12 or len(baseline)!=12:raise ValueError('Changed primary inventory')
    result={'new_branches':12,'cached_baseline_branches':12,
            'new_successful':sum(r['success'] is True for r in rows),
            'new_failed':sum(r['success'] is False for r in rows),
            'new_unknown':sum(r['success'] is None for r in rows),'origins':{},
            'candidate_identifiers':'sampling steps5/20, not RNG seed'}
    gains=[];native_gains=[];opportunity=[]
    for origin in ORIGINS:
        selected=[dict(r,candidate_seed=5,technical_duplicate=False) for r in baseline if r['origin']==origin]
        selected += [dict(r,candidate_seed=20,technical_duplicate=False) for r in rows if r['origin']==origin]
        v=values[str(origin)];v={int(k):x for k,x in v.items()}
        out=summarize_origin(selected,[5,20],list(STREAMS),v)
        if out['complete_primary_panel']:
            out.update(always_twenty_mean=out['candidate_means'][20],
                       optimistic_same_bank_best=max(out['candidate_means'].values()))
            gains.append(out['always_twenty_mean']-out['first_mean'])
            native_gains.append(out['native_mean']-out['first_mean'])
            opportunity.append(out['optimistic_same_bank_best']-out['first_mean'])
        result['origins'][str(origin)]=out
    result['complete']=len(gains)==4
    if result['complete']:
        result.update(twenty_minus_first=paired_interval(gains,671193),
                      native_minus_first=paired_interval(native_gains,671194),
                      optimistic_mean_gain_over_first=sum(opportunity)/4)
        for key in ('first_mean','always_twenty_mean','native_mean','uniform_mean','optimistic_same_bank_best','leave_one_seed_out_mean'):
            result[key]=sum(o[key] for o in result['origins'].values())/4
    return json.loads(json.dumps(result))
