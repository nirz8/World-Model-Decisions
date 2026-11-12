"""CPU-only actual endpoints; outcomes segregated from model-readable targets."""
import ast,hashlib,io,json,os,shutil
from pathlib import Path
from types import SimpleNamespace
from typing import List
os.environ['CUDA_VISIBLE_DEVICES']=''
import numpy as np
import torch
import torchvision.transforms.functional as F
from PIL import Image
from wmd.assets import sha256_file
from wmd.observation_bundle import read_bundle
from wmd.grasp_approaches import ORIGINS,PLANS,STREAMS
source=Path('/collection');out=Path('/out');run=json.loads((source/'result.json').read_text());assert run['status']=='completed'
incoming=out/'input';incoming.mkdir()
for n in ('actuals','canonical'):(incoming/n).mkdir()
ns=dict(np=np,torch=torch,F=F,Image=Image,io=io,List=List,COSMOS_IMAGE_SIZE=224);functions={}
for path,names in [(Path('/source/cosmos_policy/datasets/dataset_utils.py'),['apply_jpeg_compression_np','resize_images']),
    (Path('/source/cosmos_policy/experiments/robot/cosmos_utils.py'),['check_images_format','apply_image_transforms','prepare_images_for_model'])]:
    text=path.read_text()
    for node in ast.parse(text).body:
        if isinstance(node,ast.FunctionDef) and node.name in names:
            body=ast.get_source_segment(text,node);exec(compile(body,str(path),'exec'),ns);functions[node.name]=hashlib.sha256(body.encode()).hexdigest()
cases=[];private=[];unavailable=[]
for o in ORIGINS:
    rows=[r for r in run['new_branches']+run['baseline'] if r['origin']==o]
    assert len(rows)==12 and all(r['valid_start'] and r['completed'] and type(r['success']) is bool for r in rows)
    repeat0={p:next(r for r in rows if r['plan']==p and r['repeat']==0) for p in PLANS}
    if any(r['nominal32_receipt'] is None for r in repeat0.values()):
        unavailable.append({'origin':o,'reason':'at least one plan lacks nominal128 target; all outcomes retained'});continue
    for p in PLANS:
        cid=f'e{o}-{p}';target_name=repeat0[p]['nominal32_receipt']['observation'];target,tm=read_bundle(source/'observations'/target_name);assert tm['provenance']['boundary']=='after128'
        shutil.copytree(source/'observations'/target_name,incoming/'actuals'/cid)
        names=['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
        images=ns['prepare_images_for_model']([np.flipud(target[k]) for k in names],SimpleNamespace(use_jpeg_compression=True,trained_with_image_aug=True))
        np.savez_compressed(incoming/'canonical'/(cid+'.npz'),**dict(zip(names,images)))
        cases.append({'origin':o,'plan':p,'actual_digest':tm['digest'],'canonical_sha256':sha256_file(incoming/'canonical'/(cid+'.npz'))})
        private.append({'origin':o,'plan':p,'successes':[int(next(r for r in rows if r['plan']==p and r['continuation_seed']==s)['success']) for s in STREAMS],
            'true_proprio':np.concatenate([target[k] for k in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')]).tolist(),'target_manifest_digest':tm['digest'],'actual_repeat':0})
def write(n,x):
    with (out/n).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
with (incoming/'pack.json').open('x') as f:json.dump({'schema':'wmd.grasp-approach-target.v1','cases':cases},f,indent=2);f.write('\n')
assert not torch.cuda.is_initialized()
write('private-key.json',private)
write('report.json',{'cuda_initialized':False,'source_functions_sha256':functions,'processing':'flip once; official JPEG95,212 crop and224 resize; predictions not transformed twice',
    'collection_result_sha256':sha256_file(source/'result.json'),'cases':len(cases),'unavailable_origins':unavailable,
    'input_sha256':{str(p.relative_to(incoming)):sha256_file(p) for p in sorted(incoming.rglob('*')) if p.is_file()},'private_key_sha256':sha256_file(out/'private-key.json')})
