"""Intervene on individual saved camera images before the video encoder."""
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import torch

from previous_worker import get_context, score
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.candidate_bundle import read_candidate
from wmd.endpoint_oracle import encode_evidence
from wmd.fixed_forecast import repeated_vector_mean
from wmd.observation_bundle import read_bundle

INPUT = Path('/inputs')
OUT = Path('/out')
FIELDS = ('future_wrist_image','future_image','future_image2')


def array(t):
    return t.detach().float().cpu().numpy()


def digest(a):
    return hashlib.sha256(a.tobytes()).hexdigest()


def capture_encoding(model, operation):
    original = model.encode
    captured = []

    def capture(video):
        encoded = original(video)
        captured.append((video.clone(),encoded.contiguous().float().clone()))
        return encoded

    model.encode = capture
    try:
        result = operation()
    finally:
        model.encode = original
    assert len(captured)==1
    return result, captured[0]


@torch.inference_mode()
def main():
    gpu = int(os.environ['CUDA_VISIBLE_DEVICES'])
    assigned = {2:195,3:197}[gpu]
    adapter = CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16')
    model = adapter.model
    assert model.config.state_t==11 and not adapter.cfg.mask_current_state_action_for_value_prediction
    current, manifest = read_bundle(INPUT/'current')
    checks = json.loads((INPUT/'checks.json').read_text())
    recorded = {}
    for plan in (195,196,197):
        with np.load(INPUT/f'{plan}-actual.npz') as z:
            recorded[plan] = {key:z[key] for key in FIELDS}
    results = []
    for plan in (assigned,196):
        predicted, cm = read_candidate(INPUT/str(plan),manifest['digest'])
        native = torch.from_numpy(np.load(INPUT/f'{plan}-native.npy')).cuda()
        actual = torch.from_numpy(np.load(INPUT/f'{plan}-actual.npy')).cuda()
        norm = repeated_vector_mean(array(actual[0,:,6]))
        context,(video,clean) = capture_encoding(model, lambda: get_context(
            adapter,current,manifest['instruction'],predicted,cm,native))
        np.savez_compressed(OUT/f'context-{plan}.npz', video=array(video))
        masks = (0,7,1,2,4,3,5,6) if plan==assigned else ((0,1,2,3) if gpu==2 else (7,4,5,6))
        work = [('subset',mask) for mask in masks]
        if plan==assigned:
            work += [('exchange',mask) for mask in (7,1,2,4)]
        for family,mask in work:
            peer = 392-plan
            images = {}
            for bit,key in enumerate(FIELDS):
                selected = bool(mask & (1<<bit))
                if family=='subset':
                    images[key] = recorded[plan][key] if selected else predicted[key]
                else:
                    images[key] = recorded[peer if selected else plan][key]
            (latent,encoded,_),(modified,_) = capture_encoding(model,lambda: encode_evidence(
                model,video,clean,actual,images,norm))
            assert torch.equal(latent[:,:,:7],actual[:,:,:7]) and torch.equal(latent[:,:,10:],actual[:,:,10:])
            prefix = f'{family}-{mask}-{plan}'
            np.savez_compressed(OUT/(prefix+'.npz'), input=array(latent), encoded_cameras=array(encoded[:,:,7:10]))
            video_hash = digest(array(modified))
            for seed in (405,406,407):
                value,output = score(adapter,context,latent,seed)
                anchor = None
                if mask==7:
                    anchor = 'actual' if family=='subset' else 'exchange_camera'
                elif mask==0:
                    anchor = 'state_only'
                if anchor:
                    earlier = checks[f'{anchor}-{plan}-{seed}']
                    assert value==earlier['value'] and digest(output)==earlier['output']
                tag = f'{prefix}-{seed}'
                np.savez_compressed(OUT/(tag+'.npz'), value_frame=output[:,:,10])
                row = dict(family=family, mask=mask, plan=plan, seed=seed, value=value, tag=tag,
                           input_file=prefix+'.npz', video_sha256=video_hash, anchor=anchor)
                (OUT/(tag+'.json')).write_text(json.dumps(row))
                results.append(row)
    assert len(results)==48
    (OUT/'completed.json').write_text(json.dumps(results,indent=2))


if __name__ == '__main__':
    main()
