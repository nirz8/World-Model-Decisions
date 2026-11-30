"""Check whether the observed signed error recurs in three other saved joint proposals."""
import json
import numpy as np
from prepare import ARCHIVE,HERE,read,sha
from wmd.candidate_bundle import read_candidate
from wmd.observation_bundle import read_bundle

def main():
    rows=[]
    for o in (218,219,220,221):
        initial,sm=read_bundle(ARCHIVE/f'source-input/observations/e{o}-prefix-obs0096')
        replay=ARCHIVE/f'grasp-01/e{o}-control'
        receipt=read(replay/f'sim-replies/e{o}-base-r0/000001.json')
        actual,em=read_bundle(ARCHIVE/'grasp-01/observations'/receipt['observation'])
        assert em==receipt['observation_manifest'] and receipt['steps_executed']==32
        cmds,cm=read_candidate(ARCHIVE/f'source-input/candidates/e{o}-plan5',sm['digest'])
        np.testing.assert_array_equal(cmds['actions'],[s['actual_action'][:7] for s in receipt['steps']])
        src=ARCHIVE/f'prepare-e{o}';path=src/'source.npz';assert sha(path)==read(src/'completed.json')['source']['sha256']
        assert read(src/'completed.json')['exact_base_regeneration']
        with np.load(path) as z:frame=z['base'][0,:,6].reshape(-1)
        v=frame[:frame.size//9*9].reshape(-1,9).mean(0,dtype=np.float64).astype(np.float32)
        stats=read(src/'runtime.json')['stats'];lo,hi=[np.asarray(stats[k]) for k in ('proprio_min','proprio_max')]
        pred=(lo+(v+1)*(hi-lo)*.5)[2:5];start=initial['robot0_eef_pos'];end=actual['robot0_eef_pos']
        rows.append(dict(origin=o,recorded_delta_mm=((end-start)*1000).tolist(),joint_delta_mm=((pred-start)*1000).tolist(),
            joint_minus_actual_mm=((pred-end)*1000).tolist(),actual_mm=float(np.linalg.norm(end-start)*1000),
            joint_error_mm=float(np.linalg.norm(pred-end)*1000),source_sha256=sha(path),recorded_endpoint_digest=em['digest']))
    (HERE/'archived-joint.json').write_text(json.dumps(dict(rows=rows,discovery_start=218,other_starts=[219,220,221],
        question='Does the joint forecast put the hand too far in negative world X on the three other archived starts?'),indent=2)+'\n')
    for r in rows:print(r['origin'],r['joint_error_mm'],np.round(r['joint_minus_actual_mm'],1))
if __name__=='__main__':main()
