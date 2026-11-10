import ast,hashlib,io,json,os
os.environ['CUDA_VISIBLE_DEVICES']=''
os.environ['OMP_NUM_THREADS']='2'
import numpy as np
import torch
import torchvision.transforms.functional as F
from PIL import Image
from pathlib import Path
from types import SimpleNamespace
from typing import List
ns=dict(np=np,torch=torch,F=F,Image=Image,io=io,List=List,COSMOS_IMAGE_SIZE=224)
functions={}
for path,names in [(Path('/source/cosmos_policy/datasets/dataset_utils.py'),['apply_jpeg_compression_np','resize_images']),
                   (Path('/source/cosmos_policy/experiments/robot/cosmos_utils.py'),['check_images_format','apply_image_transforms','prepare_images_for_model'])]:
 text=path.read_text();tree=ast.parse(text)
 for node in tree.body:
  if isinstance(node,ast.FunctionDef) and node.name in names:
   segment=ast.get_source_segment(text,node);exec(compile(segment,str(path),'exec'),ns);functions[node.name]=hashlib.sha256(segment.encode()).hexdigest()
with np.load('/input.npz',allow_pickle=False) as z:
 names=['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
 source=[np.flipud(z[k]) for k in names]
exact=ns['prepare_images_for_model'](source,SimpleNamespace(use_jpeg_compression=True,trained_with_image_aug=True))
approx=[]
for a in source:
 buffer=io.BytesIO();Image.fromarray(a).save(buffer,format='JPEG',quality=95);buffer.seek(0)
 im=Image.open(buffer);size=int(224*.9**.5);offset=int(round((224-size)/2))
 approx.append(np.array(im.crop((offset,offset,offset+size,offset+size)).resize((224,224),Image.Resampling.BILINEAR)))
approx=np.stack(approx);d=np.abs(exact.astype(np.int16)-approx.astype(np.int16))
np.savez_compressed('/out/reference.npz',**{k:v for k,v in zip(names,exact)})
report={'scope':'CPU-only exact pinned image functions compared with PIL review replica','torch_version':torch.__version__,'cuda_initialized':torch.cuda.is_initialized(),'source_functions_sha256':functions,'source_input_sha256':hashlib.sha256(Path('/input.npz').read_bytes()).hexdigest(),'crop_size':size,'offset':offset,'max_abs_difference':int(d.max()),'changed_channels':int(np.count_nonzero(d)),'mean_abs_difference':float(d.mean()),'per_camera':{k:{'max_abs':int(v.max()),'changed_channels':int(np.count_nonzero(v))} for k,v in zip(names,d)}}
assert not report['cuda_initialized']
Path('/out/report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
