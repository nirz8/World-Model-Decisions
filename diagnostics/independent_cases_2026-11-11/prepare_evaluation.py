"""CPU-only split of legal future evidence from private continuation outcomes."""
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
from wmd.independent_cases import ORIGINS,PLANS,STREAMS
source=Path('/collection');out=Path('/out');run=json.loads((source/'result.json').read_text());assert run['status']=='completed'
incoming=out/'input';incoming.mkdir()
for n in ('observations','candidates','actuals','canonical'):(incoming/n).mkdir()
ns=dict(np=np,torch=torch,F=F,Image=Image,io=io,List=List,COSMOS_IMAGE_SIZE=224);functions={}
for path,names in [(Path('/source/cosmos_policy/datasets/dataset_utils.py'),['apply_jpeg_compression_np','resize_images']),
    (Path('/source/cosmos_policy/experiments/robot/cosmos_utils.py'),['check_images_format','apply_image_transforms','prepare_images_for_model'])]:
    text=path.read_text()
    for n in ast.parse(text).body:
        if isinstance(n,ast.FunctionDef) and n.name in names:
            body=ast.get_source_segment(text,n);exec(compile(body,str(path),'exec'),ns);functions[n.name]=hashlib.sha256(body.encode()).hexdigest()
cases=[];private=[];unavailable=[]
for o in ORIGINS:
    origin=run['origins'][str(o)];rows=[r for r in run['branches'] if r['origin']==o]
    if not origin['eligible']:
        unavailable.append({'origin':o,'reason':origin['reason']});continue
    assert len(rows)==6 and all(r['valid_start'] and r['completed'] and type(r['success']) is bool for r in rows)
    repeat0={p:next(r for r in rows if r['plan_steps']==p and r['repeat']==0) for p in PLANS}
    if any(r['nominal32_receipt'] is None for r in repeat0.values()):
        unavailable.append({'origin':o,'reason':'at least one plan has no full nominal128 target; task outcomes retained'});continue
    name=origin['anchor_observation'];shutil.copytree(source/'observations'/name,incoming/'observations'/name)
    for p in PLANS:
        proposal=origin['plans'][str(p)];candidate=proposal['candidate'];shutil.copytree(source/'candidates'/candidate,incoming/'candidates'/candidate)
        cid=hashlib.sha256(f'independent-evidence-v1:{o}:{p}'.encode()).hexdigest()[:24]
        target_name=repeat0[p]['nominal32_receipt']['observation'];target,tm=read_bundle(source/'observations'/target_name)
        assert tm['provenance']['boundary']=='after128'
        shutil.copytree(source/'observations'/target_name,incoming/'actuals'/cid)
        names=['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
        images=ns['prepare_images_for_model']([np.flipud(target[k]) for k in names],SimpleNamespace(use_jpeg_compression=True,trained_with_image_aug=True))
        np.savez_compressed(incoming/'canonical'/(cid+'.npz'),**dict(zip(names,images)))
        cases.append({'id':cid,'origin':o,'plan_steps':p,'observation':name,'candidate':candidate,
            'input_digest':origin['anchor_manifest']['digest'],'candidate_digest':proposal['manifest']['digest'],
            'actual':{'manifest_digest':tm['digest'],'canonical_sha256':sha256_file(incoming/'canonical'/(cid+'.npz'))}})
        private.append({'id':cid,'origin':o,'plan_steps':p,
            'successes':[int(next(r for r in rows if r['plan_steps']==p and r['continuation_seed']==s)['success']) for s in STREAMS],
            'true_proprio':np.concatenate([target[k] for k in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')]).tolist(),
            'target_manifest_digest':tm['digest'],'actual_repeat':0})
def write(n,x):
    with (out/n).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
with (incoming/'pack.json').open('x') as f:json.dump({'schema':'wmd.independent-evidence-input.v1','cases':cases},f,indent=2);f.write('\n')
assert not torch.cuda.is_initialized()
write('private-key.json',private)
write('report.json',{'cuda_initialized':False,'source_functions_sha256':functions,'processing':'flip once; official JPEG95,212 crop and224 resize; predictions not transformed twice',
     'collection_result_sha256':sha256_file(source/'result.json'),'cases':len(cases),'unavailable_origins':unavailable,
     'input_sha256':{str(p.relative_to(incoming)):sha256_file(p) for p in sorted(incoming.rglob('*')) if p.is_file()},'private_key_sha256':sha256_file(out/'private-key.json')})
