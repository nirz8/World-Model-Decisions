"""Prepare disjoint legal forecast inputs and image-only codec controls."""
from pathlib import Path
import hashlib
import json
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/cosmos_push_2026-11-24'
TASK='Push the block past the post and over the finish line.'
NAMES=('robot0_eye_in_hand_image','robot0_agentview_left_image','robot0_agentview_right_image',
       'robot0_eef_pos','robot0_eef_quat','robot0_gripper_qpos')

def archive(seed,plan):
    rel='same_side_push_2026-11-24/pilot01' if seed>=4500 else 'steered_push_2026-11-23/mirrorC'
    return ROOT/'outputs'/rel/'results'/f'{seed}-{plan}-0'

def prepare():
    pred,codec=OUT/'predict-input',OUT/'codec-input'
    for d in (pred,codec):d.mkdir(exist_ok=True)
    for seed in (4400,4401,*range(4500,4508)):
        plans=('tight','wide') if seed>=4500 else ('left','right')
        start=None
        for plan in plans:
            d=archive(seed,plan)
            with np.load(d/'obs0.npz') as z: now={k:z[k] for k in NAMES}
            if start is None:
                start=now
                np.savez_compressed(pred/f'{seed}.npz',**now)
            else:
                assert all(np.array_equal(now[k],start[k]) for k in NAMES)
            assert np.load(d/'commands.npy').shape==(96,7)
            np.save(pred/f'{seed}-{plan}.npy',np.load(d/'commands.npy')[:32])
            with np.load(d/'obs32.npz') as z:
                frames={f'early{i}':z[k] for i,k in enumerate(NAMES[:3])}
            frames.update({f'initial{i}':now[k] for i,k in enumerate(NAMES[:3])})
            np.savez_compressed(codec/f'{seed}-{plan}.npz',**frames)
    (pred/'instruction.txt').write_text(TASK)
    paths=sorted((*pred.iterdir(),*codec.iterdir()))
    (OUT/'inputs.json').write_text(json.dumps({str(p.relative_to(OUT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2)+'\n')

if __name__=='__main__':prepare()
