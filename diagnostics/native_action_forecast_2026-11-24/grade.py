"""Compare directly measured hand endpoints and verify network traces and cached controls."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from prepare import ARCHIVE, CANONICAL, CANDIDATE, END, HERE, OUT, SOURCE, START, ROOT, read, sha

SEEDS = (195,305,306,307)
CAMERAS = {'future_wrist_image':'robot0_eye_in_hand_image', 'future_image':'robot0_agentview_left_image',
           'future_image2':'robot0_agentview_right_image'}
def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def grade(run):
    path=OUT/run
    assert (path/'status.txt').read_text().strip()=='0'
    runtime=read(path/'runtime.json')
    assert runtime['original_joint_exact'] and runtime['exact_commands']
    stats=read(ARCHIVE/'prepare-e218/runtime.json')['stats']
    assert all(np.array_equal(stats[k],v) for k,v in runtime['stats'].items())
    lo,hi=[np.asarray(stats[k]) for k in ('proprio_min','proprio_max')]
    start=np.load(START/'observation.npz')['robot0_eef_pos']
    end=np.load(END/'observation.npz')['robot0_eef_pos']
    truth=(end-start)*1000;length=np.linalg.norm(truth);axis=truth/length
    rows=[];traces=read(path/'trace.json');trace_summary={}
    assert len(traces)==runtime['network_forwards']
    with np.load(SOURCE) as z:archived=z['base']
    with np.load(CANONICAL) as z:actual={k:z[v] for k,v in CAMERAS.items()}
    with np.load(path/'representations.npz') as z:representations=dict(z)
    variants=[('joint',195),*((v,s) for v in ('native','commands') for s in SEEDS)]
    for name,seed in variants:
        tag=f'{name}-{seed}'
        with np.load(path/f'{tag}.npz') as z:
            assert set(z.files)=={'latent',*CAMERAS}
            lat=z['latent']
            if name=='joint':
                np.testing.assert_array_equal(lat,archived)
                with np.load(CANDIDATE/'candidate.npz') as original:
                    for k in CAMERAS:np.testing.assert_array_equal(z[k],original[k])
            else:
                np.testing.assert_array_equal(lat[:,:,:5],archived[:,:,:5])
                np.testing.assert_array_equal(lat[0,:,5],representations[name])
            # The nine normalized state numbers are tiled; discard the incomplete final copy.
            flat=lat[0,:,6].reshape(-1)
            normalized=flat[:flat.size//9*9].reshape(-1,9).mean(axis=0,dtype=np.float64).astype(np.float32)
            hand=(lo+(normalized+1)*(hi-lo)*.5)[2:5]
            delta=(hand-start)*1000
            camera_errors={k:float(np.abs(z[k].astype(float)-v).mean()/255) for k,v in actual.items()}
            rows.append(dict(variant=name,seed=seed,hand_m=hand.tolist(),movement_mm=delta.tolist(),
                length_mm=float(np.linalg.norm(delta)),along_actual_mm=float(delta@axis),
                endpoint_error_mm=float(np.linalg.norm((hand-end)*1000)),camera_mae=camera_errors,
                mean_camera_mae=float(np.mean(list(camera_errors.values()))),sha256=sha(path/f'{tag}.npz')))
        branch=[x for x in traces if (x['variant'],x['seed'])==(name,seed)]
        assert branch,tag
        for entry in branch:
            assert entry['mask'][6:]==[0.]*5 and all(v in (0.,1.) for v in entry['mask'])
        on=[x for x in branch if x['mask'][5]==1.]
        if name=='joint':
            assert not on and any(x['mask'][:5]==[1.]*5 for x in branch)
        else:
            assert on and all(x['mask'][:6]==[1.]*6 and x['max_network_action_error']==0.
                              and x['action_sha']==x['expected_action_sha'] for x in on),tag
        trace_summary[tag]=dict(network_evaluations=len(branch),action_conditioned_evaluations=len(on),
            masks=[list(m) for m in sorted(set(tuple(x['mask']) for x in branch))])
    paired=[]
    for seed in SEEDS:
        sides=[[x for x in traces if x['variant']==name and x['seed']==seed] for name in ('native','commands')]
        assert len(sides[0])==len(sides[1])
        # The first denoiser call compares the same current observation, future noise and step.
        for key in ('mask','current_sha','future_input_sha','timesteps_sha'):assert sides[0][0][key]==sides[1][0][key],key
        for a,b in zip(*sides):
            assert a['mask']==b['mask'] and a['timesteps_sha']==b['timesteps_sha']
            if a['mask'][5]==1.:assert a['action_sha']!=b['action_sha']
        a,b=[next(r for r in rows if (r['variant'],r['seed'])==(v,seed)) for v in ('native','commands')]
        paired.append(dict(seed=seed,change_in_endpoint_mm=float(np.linalg.norm(np.subtract(a['hand_m'],b['hand_m']))*1000),
                           change_in_error_mm=b['endpoint_error_mm']-a['endpoint_error_mm']))
    # Measure how precisely the same hand readout decodes a supplied true endpoint.
    oracle=ARCHIVE/'post-e218/base-oracle.npz'
    oracle_record=next(r['evidence_file'] for r in read(ARCHIVE/'post-e218/completed.json')['scores']
                       if r['plan']=='base' and r['evidence']=='actual_endpoint_oracle')
    assert sha(oracle)==oracle_record['sha256']
    with np.load(oracle) as z:
        flat=z['latent'][0,:,6].reshape(-1)
        v=flat[:flat.size//9*9].reshape(-1,9).mean(axis=0,dtype=np.float64)
        decoded=(lo+(v+1)*(hi-lo)*.5)[2:5]
    reported_error=float(np.linalg.norm(decoded-end)*1000)
    assert all(sha(OUT/'input'/k)==v for k,v in read(HERE/'provenance.json')['legal_input_files'].items())
    return dict(case=218,actual_movement_mm=truth.tolist(),actual_length_mm=length,stationary_error_mm=length,
        forecasts=rows,paired=paired,network=trace_summary,recorded_hand_readout_error_mm=reported_error,commands_bit_identical=True,original_joint_exact=True,
        raw_vs_commands_slot_rms=float(np.sqrt(np.mean((representations['native']-representations['commands'])**2))),
        input_checksums=read(HERE/'provenance.json')['legal_input_files'],
        trace_sha256=sha(path/'trace.json'),new_simulator_trials=0,independent_starts=1)

if __name__=='__main__':
    result=grade(sys.argv[1] if len(sys.argv)>1 else 'check02')
    (HERE/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for r in result['forecasts']:
        print(r['variant'],r['seed'],*[round(r[k],3) for k in ('length_mm','along_actual_mm','endpoint_error_mm','mean_camera_mae')])
    print(result['paired'])
