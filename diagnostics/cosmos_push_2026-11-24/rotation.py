"""Separate translational and angular parts of each readable paired forecast."""
import json
import numpy as np
from measure_bank import HERE,archive
def angle(m):
    d=np.diff(np.array(m),axis=0)[0]
    return np.arctan2(d[1],d[0])
def difference(v):
    r=angle(v[1])-angle(v[0])
    return float(np.rad2deg(np.arctan2(np.sin(r),np.cos(r))))
rows=[]
for row in json.loads((HERE/'results.json').read_text())['rows']:
    origin=row['origin'];plans=('tight','wide')
    true=[json.loads((archive(origin,p)/'result.json').read_text())['endpoint']['truth'] for p in plans]
    for s in (305,306,307):
        m=[next(e['marks'] for e in row['endpoints'] if e['seed']==s and e['plan']==p) for p in plans]
        good=all(i is not None for i in m)
        rows.append(dict(origin=origin,seed=s,actual_difference_deg=difference(true),forecast_difference_deg=difference(m) if good else None))
(HERE/'rotation.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
