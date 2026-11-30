"""CPU exercise of exact pinned action-conditioning helpers; no model load."""
import ast,hashlib,json,os
from pathlib import Path
os.environ['CUDA_VISIBLE_DEVICES']=''
import numpy as np
import torch
from wmd.assets import sha256_file
from wmd.grasp_approaches import action_normalization
from wmd.release_comparison import desired_actions,PLANS
ns={'torch':torch,'np':np};functions={}
for path,names in [(Path('/source/cosmos_policy/models/policy_text2world_model.py'),['replace_latent_with_action_chunk','replace_latent_with_proprio']),
                   (Path('/source/cosmos_policy/experiments/robot/cosmos_utils.py'),['extract_action_chunk_from_latent_sequence','unnormalize_actions'])]:
    source=path.read_text()
    for node in ast.parse(source).body:
        if isinstance(node,ast.FunctionDef) and node.name in names:
            body=ast.get_source_segment(source,node);exec(compile(body,str(path),'exec'),ns);functions[node.name]=hashlib.sha256(body.encode()).hexdigest()
assert len(functions)==4
stats={k:np.asarray(v) for k,v in json.loads(Path('/inputs/action-stats.json').read_text()).items()}
pack=json.loads(Path('/inputs/pack.json').read_text());torch.manual_seed(195);latent=torch.randn(1,16,11,28,28);rows=[]
for case in pack['cases']:
    for plan in PLANS:
        desired=np.asarray(desired_actions(plan));norm=action_normalization(desired,stats)
        changed=ns['replace_latent_with_action_chunk','replace_latent_with_proprio'](latent.clone(),torch.from_numpy(norm)[None],torch.tensor([5]))
        assert torch.equal(changed[:,:,:5],latent[:,:,:5]) and torch.equal(changed[:,:,6:],latent[:,:,6:])
        decoded=ns['extract_action_chunk_from_latent_sequence'](changed,(32,7),torch.tensor([5])).float().numpy()
        physical=ns['unnormalize_actions'](decoded,stats)[0];error=float(abs(physical-desired).max());assert error<=1e-6
        assert np.array_equal(physical[:,:6],np.repeat(physical[:1,:6],32,axis=0))
        rows.append({'case':case['id'],'plan':plan,'action_roundtrip_max_abs':error,'maximum_normalized_action_abs':float(abs(norm).max()),'other_frames_unchanged':True})
from wmd.fixed_forecast import repeated_vector_mean
known=torch.tensor([[-.8,-.6,-.4,-.2,0.,.2,.4,.6,.8]],dtype=torch.bfloat16)
probe=ns['replace_latent_with_proprio'](latent.clone(),known,torch.tensor([6]))
roundtrip=float(np.max(np.abs(repeated_vector_mean(probe[0,:,6].float().numpy())-known[0].float().numpy())))
assert roundtrip<=1e-6 and len(rows)==16 and not torch.cuda.is_initialized()
with Path('/out/report.json').open('x') as f:json.dump({'cpu_only':True,'cuda_initialized':False,'normalized_proprio_roundtrip_max_abs':roundtrip,'controls':rows,'source_functions_sha256':functions,'action_stats_sha256':sha256_file('/inputs/action-stats.json')},f,indent=2);f.write('\n')
