"""Use the existing pinned official CPU transforms; never initialize CUDA."""
import ast
import hashlib
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import List

os.environ['CUDA_VISIBLE_DEVICES']=''
import numpy as np
import torch
import torchvision.transforms.functional as F
from PIL import Image

ns=dict(np=np,torch=torch,F=F,Image=Image,io=io,List=List,COSMOS_IMAGE_SIZE=224)
functions={}
for path,names in [(Path('/source/cosmos_policy/datasets/dataset_utils.py'),['apply_jpeg_compression_np','resize_images']),
                   (Path('/source/cosmos_policy/experiments/robot/cosmos_utils.py'),['check_images_format','apply_image_transforms','prepare_images_for_model'])]:
    source=path.read_text()
    for node in ast.parse(source).body:
        if isinstance(node,ast.FunctionDef) and node.name in names:
            text=ast.get_source_segment(source,node);exec(compile(text,str(path),'exec'),ns)
            functions[node.name]=hashlib.sha256(text.encode()).hexdigest()
spec=json.loads(Path('/inputs/spec.json').read_text());files={}
names=['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
for label,expected in spec['observations'].items():
    assert len(label)==64 and label==expected
    path=Path('/inputs/observations')/label/'observation.npz'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
    with np.load(path,allow_pickle=False) as z:
        images=[np.flipud(z[k]) for k in names]
    result=ns['prepare_images_for_model'](images,SimpleNamespace(use_jpeg_compression=True,trained_with_image_aug=True))
    output=Path('/out')/(label+'.npz');np.savez_compressed(output,**dict(zip(names,result)))
    files[output.name]={'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'source_npz_sha256':expected}
assert not torch.cuda.is_initialized()
Path('/out/report.json').write_text(json.dumps({'display_domain':'official-evaluation-canonical-geometry.v1',
    'torch_version':torch.__version__,'cuda_initialized':False,'source_functions_sha256':functions,'files':files,
    'processing':'flip raw once; official JPEG95,212 center crop then224 resize'},indent=2)+'\n')
