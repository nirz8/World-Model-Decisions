"""One fixed independent replication; original eight-state screen remains unchanged."""
from wmd.mug_release_native_reach import require_protocol as native_protocol
from wmd.mug_release_varied import PLANS,decision_delta,geometry_score,held_precondition
ORIGINS=tuple(range(230,238))
def case(p,origin):
    if origin not in ORIGINS:raise ValueError('Unallocated replication origin')
    return next(c for c in p['cases'] if c['origin']==origin)
def require_protocol(p):
    q=dict(p);q.update(schema='wmd.mug-release-native-reach.v1',simulator_jobs_maximum=34)
    q['cases']=[dict(c,origin=c['origin']-8) for c in p['cases']];q['repeat_controls']=[dict(c,origin=c['origin']-8) for c in p['repeat_controls']]
    native_protocol(q)
    if p['schema']!='wmd.mug-release-replication.v1' or p['simulator_jobs_maximum']!=35 or p['control_jobs']!=1 or [c['origin'] for c in p['cases']]!=list(ORIGINS):raise ValueError('Changed replication')
