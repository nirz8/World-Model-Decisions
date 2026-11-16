"""Six native reach requests only; mounts contain legal images and no task state."""
import json,time
from pathlib import Path
import numpy as np
import torch
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.assets import sha256_file
from wmd.candidate_bundle import write_candidate
from wmd.observation_bundle import read_bundle
from wmd.pilot_exchange import publish,receive,label
root=Path('/exchange');out=Path('/outputs');started=time.monotonic();calls=[];status='loading'
cfg=json.loads(Path('/workspace/configs/mug-release-native-reach-2026-11-16.json').read_text())
try:
    assert sha256_file('/opt/cosmos-policy/cosmos_policy/experiments/robot/cosmos_utils.py')==cfg['installed_cosmos_utils_sha256']
    model=CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16')
    publish(root/'replies/ready.json',{'status':'ready','load_seconds':time.monotonic()-started,'runtime_profile':model.runtime_profile});status='ready'
    for index in range(1,8):
        cmd=receive(root/'control'/f'{index:06d}.json',timeout=180)
        dest=root/'replies'/f'{index:06d}.json'
        if cmd=={'kind':'stop'}:publish(dest,{'status':'stopped','queries':len(calls)});status='completed';break
        assert index<=6,'Only six prefix query slots allocated'
        if cmd=={'kind':'skip'}:publish(dest,{'status':'skipped'});continue
        assert set(cmd)=={'kind','observation','candidate','seed','denoising_steps'} and cmd['kind']=='generate' and cmd['seed']==195 and cmd['denoising_steps']==5
        obs,m=read_bundle(root/'observations'/label(cmd['observation']));assert m['provenance']['boundary'] in ('initial','after16','after32','after48','after64','after80')
        torch.cuda.reset_peak_memory_stats();t=time.monotonic();result=model.generate(obs,m['instruction'],195,denoising_steps=5);torch.cuda.synchronize()
        manifest=write_candidate(root/'candidates'/label(cmd['candidate']),{'actions':np.asarray(result['actions']),**result['future_image_predictions']},m['digest'],195,result['value_prediction'],result['runtime_profile'])
        record={'status':'generated','index':index,'manifest':manifest,'seconds':time.monotonic()-t,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'denoising_steps':5};calls.append(record);publish(dest,record)
    assert status=='completed','No clean stop received'
except BaseException as exc:
    status='incomplete';raise
finally:publish(out/'model-result.json',{'status':status,'calls':calls,'queries':len(calls),'seconds':time.monotonic()-started,'maximum_queries':6,'training':False})
