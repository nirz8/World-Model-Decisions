"""CPU-only nominal416 endpoints; legal public pack excludes all outcomes."""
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
source=Path('/collection');out=Path('/out');run=json.loads((source/'result.json').read_text());assert run['status']=='completed' and len(run['episodes'])==18
incoming=out/'input';incoming.mkdir();(incoming/'actuals').mkdir();(incoming/'canonical').mkdir()
ns=dict(np=np,torch=torch,F=F,Image=Image,io=io,List=List,COSMOS_IMAGE_SIZE=224);functions={}
for path,names in [(Path('/source/cosmos_policy/datasets/dataset_utils.py'),['apply_jpeg_compression_np','resize_images']),
                   (Path('/source/cosmos_policy/experiments/robot/cosmos_utils.py'),['check_images_format','apply_image_transforms','prepare_images_for_model'])]:
    text=path.read_text()
    for node in ast.parse(text).body:
        if isinstance(node,ast.FunctionDef) and node.name in names:
            body=ast.get_source_segment(text,node);exec(compile(body,str(path),'exec'),ns);functions[node.name]=hashlib.sha256(body.encode()).hexdigest()
cases=[];private=[];unavailable=[]
for row in run['episodes']:
    if row['repeat']:continue
    cid=f'e{row["origin"]}-{row["grasp"]}';name=cid+'-'+row['plan']
    if not row['nominal416_available']:
        unavailable.append({'case':cid,'plan':row['plan'],'reason':'first native success precedes nominal endpoint; outcome retained'});continue
    actual,m=read_bundle(source/'endpoints'/name);assert m['provenance']['boundary']=='after416';shutil.copytree(source/'endpoints'/name,incoming/'actuals'/name)
    keys=['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
    images=ns['prepare_images_for_model']([np.flipud(actual[k]) for k in keys],SimpleNamespace(use_jpeg_compression=True,trained_with_image_aug=True))
    np.savez_compressed(incoming/'canonical'/(name+'.npz'),**dict(zip(keys,images)))
    cases.append({'case':cid,'origin':row['origin'],'plan':row['plan'],'actual_digest':m['digest'],'canonical_sha256':sha256_file(incoming/'canonical'/(name+'.npz'))})
    private.append({'case':cid,'plan':row['plan'],'success':row['success'],'true_proprio':np.concatenate([actual[k] for k in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')]).tolist()})
with (incoming/'pack.json').open('x') as f:json.dump({'schema':'wmd.release-comparison-target.v1','cases':cases},f,indent=2);f.write('\n')
with (out/'private-key.json').open('x') as f:json.dump(private,f,indent=2);f.write('\n')
assert not torch.cuda.is_initialized()
with (out/'report.json').open('x') as f:json.dump({'cpu_only':True,'cuda_initialized':False,'source_functions_sha256':functions,'processing':'flip once; official JPEG95/212 crop/224 resize; no second transform of predictions','cases':len(cases),'unavailable':unavailable,'collection_result_sha256':sha256_file(source/'result.json'),'private_key_sha256':sha256_file(out/'private-key.json'),'input_sha256':{str(p.relative_to(incoming)):sha256_file(p) for p in sorted(incoming.rglob('*')) if p.is_file()}},f,indent=2);f.write('\n')
