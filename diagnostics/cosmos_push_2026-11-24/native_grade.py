"""Grade the familiar-task control against simulator wrist positions."""
import json
from pathlib import Path
import numpy as np
from measure_bank import HERE,OUT,ROOT
base=ROOT/'outputs/grasp_approaches_2026-11-12/mirror'
rows=[]
for o in range(218,222):
    plans=('side_minus','side_plus');actual=[]
    for p in plans:
        with np.load(base/f'preprocess/input/actuals/e{o}-{p}/observation.npz') as z:actual.append(z['robot0_eef_pos'])
        with np.load(base/f'prepare-e{o}/{p}-conditioned.npz') as z:assert np.array_equal(z['desired_actions'],np.load(OUT/f'native-input/{o}-{p}.npy'))
    raw=[np.load(OUT/'native-input'/f'{o}-{p}.npy') for p in plans]
    assert np.any(raw[0]!=raw[1])
    true=(actual[1]-actual[0])*1000;prediction=[]
    for s in (305,306,307):
        endpoints=[]
        for p in plans:
            with np.load(OUT/f'native{2+o%2}/{o}-{p}-{s}.npz') as z:
                assert z['command_error']<=1e-6 and z['hand'].shape==(3,) and np.isfinite(z['hand']).all()
                endpoints.append(z['hand'])
        prediction.append((endpoints[1]-endpoints[0])*1000)
    mean=np.mean(prediction,axis=0)
    rows.append(dict(origin=o,actual_mm=true.tolist(),predicted_mm=np.array(prediction).tolist(),actual_size_mm=float(np.linalg.norm(true)),predicted_mean_size_mm=float(np.linalg.norm(mean)),projection_sign=bool(mean@true>0),error_mm=float(np.linalg.norm(mean-true))))
for gpu in (2,3):assert (OUT/f'native{gpu}'/'status.txt').read_text().strip()=='0'
(HERE/'native-matched.json').write_text(json.dumps(dict(origins=4,samples=24,steps=5,horizon=32,reads='native robot-state hand position',rows=rows),indent=2)+'\n')
print([(r['origin'],r['actual_size_mm'],r['predicted_mean_size_mm'],r['projection_sign']) for r in rows])
