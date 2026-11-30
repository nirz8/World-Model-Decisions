"""Report absolute motion alongside action differences, in the calibrated table frame."""
import json
import numpy as np
from measure_bank import HERE,archive
rows=[]
for row in json.loads((HERE/'results.json').read_text())['rows']:
    for e in row['endpoints']:
        r=json.loads((archive(row['origin'],e['plan'])/'result.json').read_text())
        start=np.array(r['initial']['truth']).mean(axis=0);actual=np.array(r['endpoint']['truth']).mean(axis=0)
        computed=None if not e['readable'] else (np.array(e['marks']).mean(axis=0)-start)*1000
        rows.append(dict(origin=row['origin'],plan=e['plan'],seed=e['seed'],real_mm=((actual-start)*1000).tolist(),forecast_mm=None if computed is None else computed.tolist()))
(HERE/'displacements.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
