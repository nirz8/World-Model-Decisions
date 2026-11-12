"""Only ordinary5-step continuations from legal images/proprio; no grasp truth."""
import json
from pathlib import Path
import time
import numpy as np
import torch
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.assets import sha256_file
from wmd.candidate_bundle import write_candidate
from wmd.observation_bundle import read_bundle
from wmd.pilot_exchange import label,publish,receive

root=Path('/pilot');start=time.monotonic()
cfg=json.loads(Path('/workspace/configs/grasp-completion-2026-11-12.json').read_text())
source=Path('/opt/cosmos-policy/cosmos_policy/experiments/robot/cosmos_utils.py')
assert sha256_file(source)==cfg['installed_cosmos_utils_sha256']
model=CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16')
publish(root/'replies/ready.json',{'status':'ready','load_seconds':time.monotonic()-start,'runtime_profile':model.runtime_profile})
for index in range(1,80):
    dest=root/'replies'/f'{index:06d}.json'
    try:
        cmd=receive(root/'control'/f'{index:06d}.json',timeout=700)
        if cmd=={'kind':'stop'}:
            publish(dest,{'status':'stopped','queries':index-1});break
        if index>78 or set(cmd)!={'kind','observation','candidate','seed','denoising_steps','purpose'} or cmd['kind']!='generate':
            raise ValueError('Unallocated model request')
        if cmd['purpose']!='continuation' or cmd['seed'] not in (195,196,197):
            raise ValueError('Unallocated model purpose/seed')
        if cmd['denoising_steps']!=5:raise ValueError('Wrong sampling budget')
        obs,m=read_bundle(root/'observations'/label(cmd['observation']))
        torch.cuda.reset_peak_memory_stats();t=time.monotonic()
        result=model.generate(obs,m['instruction'],cmd['seed'],denoising_steps=cmd['denoising_steps'])
        torch.cuda.synchronize();name=label(cmd['candidate'])
        manifest=write_candidate(root/'candidates'/name,{'actions':np.asarray(result['actions']),**result['future_image_predictions']},
                                 m['digest'],cmd['seed'],result['value_prediction'],result['runtime_profile'])
        publish(dest,{'status':'generated','candidate':name,'manifest':manifest,'seconds':time.monotonic()-t,
                      'denoising_steps':cmd['denoising_steps'],'purpose':cmd['purpose'],
                      'peak_allocated_bytes':torch.cuda.max_memory_allocated()})
    except Exception as exc:
        publish(dest,{'status':'error','error':repr(exc)});raise
