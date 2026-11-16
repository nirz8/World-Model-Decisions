"""Single bounded correction from copied reach commands to state-matched native reach."""
from wmd.mug_release_varied import ORIGINS,PLANS,case,decision_delta,geometry_score,held_precondition
from wmd.mug_release_varied import require_protocol as varied_protocol

def require_protocol(p):
    q=dict(p);q.update(schema='wmd.mug-release-varied.v1',model_calls=0,coordinator_timeout_seconds=10500);varied_protocol(q)
    expected={'schema':'wmd.mug-release-native-reach.v1','model_calls':48,'model_jobs_maximum':8,'model_queries_per_origin':6,
       'model_job_timeout_seconds':600,'prefix_job_timeout_seconds':720,'coordinator_timeout_seconds':13000,'model_gpu':2,
       'installed_cosmos_utils_sha256':'9cc1e4d7c8060b0d7a0479803de91123858150f652ef31c6e7c0e038ce75f003'}
    if any(p.get(k)!=v for k,v in expected.items()) or any(c['gpu']!=1 for c in p['cases']):raise ValueError('Changed native reach correction')
