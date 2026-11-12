"""Exercise pinned official action injection/extraction without loading a model."""
import ast,hashlib,json,os
from pathlib import Path
os.environ['CUDA_VISIBLE_DEVICES']=''
import numpy as np
import torch
from wmd.assets import sha256_file
from wmd.candidate_bundle import read_candidate
from wmd.grasp_approaches import PLANS,edit_actions,action_normalization
ns={'torch':torch,'np':np};functions={}
for path,names in [(Path('/source/cosmos_policy/models/policy_text2world_model.py'),['replace_latent_with_action_chunk']),
    (Path('/source/cosmos_policy/experiments/robot/cosmos_utils.py'),['extract_action_chunk_from_latent_sequence','unnormalize_actions'])]:
    text=path.read_text()
    for node in ast.parse(text).body:
        if isinstance(node,ast.FunctionDef) and node.name in names:
            body=ast.get_source_segment(text,node);exec(compile(body,str(path),'exec'),ns);functions[node.name]=hashlib.sha256(body.encode()).hexdigest()
assert len(functions)==3
stats={k:np.asarray(v) for k,v in json.loads(Path('/inputs/action-stats.json').read_text()).items()}
pack=json.loads(Path('/inputs/pack.json').read_text());torch.manual_seed(195);latent=torch.randn(1,16,11,28,28);rows=[]
for case in pack['cases']:
    candidate,cm=read_candidate(Path('/inputs/candidates')/case['candidate'],case['input_digest'])
    for plan in PLANS:
        desired=edit_actions(candidate['actions'],plan);norm=action_normalization(desired,stats)
        altered=ns['replace_latent_with_action_chunk'](latent.clone(),torch.from_numpy(norm)[None],torch.tensor([5]))
        assert torch.equal(altered[:,:,:5],latent[:,:,:5]) and torch.equal(altered[:,:,6:],latent[:,:,6:])
        decoded=ns['extract_action_chunk_from_latent_sequence'](altered,(32,7),torch.tensor([5])).float().numpy()
        physical=ns['unnormalize_actions'](decoded,stats)[0];error=float(abs(physical-desired).max());assert error<=1e-6
        rows.append({'origin':case['origin'],'plan':plan,'action_roundtrip_max_abs':error,'unchanged_other_frames':True})
assert len(rows)==16 and not torch.cuda.is_initialized()
with Path('/out/report.json').open('x') as f:json.dump({'cpu_only':True,'cuda_initialized':False,'controls':rows,'source_functions_sha256':functions,'action_stats_sha256':sha256_file('/inputs/action-stats.json')},f,indent=2);f.write('\n')
