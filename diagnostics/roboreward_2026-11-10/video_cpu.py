"""CPU-only check that video tokens correspond to nonempty RGB evidence."""
import json
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from transformers import AutoProcessor,AutoConfig
from wmd.assets import sha256_file
from wmd.roboreward_video import validate_public

pack=validate_public(json.loads(Path('/inputs/pack.json').read_text()))
p=AutoProcessor.from_pretrained('/model',local_files_only=True,trust_remote_code=False,
                                min_pixels=224*224,max_pixels=224*224)
config=AutoConfig.from_pretrained('/model',local_files_only=True,trust_remote_code=False)
report={'cuda_initialized':False,'pack_sha256':sha256_file(Path('/inputs/pack.json')),'cases':[]}
for c in pack['cases']:
    images=[]
    for im in c['target']:
        path=Path('/inputs/images')/im['file'];assert sha256_file(path)==im['sha256']
        images.append(np.asarray(Image.open(path).convert('RGB')))
    content=[{'type':'video'} for _ in images]+[{'type':'text','text':pack['prompt']}]
    text=p.apply_chat_template([{'role':'user','content':content}],tokenize=False,add_generation_prompt=True)
    inputs=p(text=[text],videos=[np.stack([im,im]) for im in images],
        video_metadata=[{'fps':1.0,'total_num_frames':2,'duration':2.0,'frames_indices':[0,1]} for _ in images],
        do_sample_frames=False,padding=True,return_tensors='pt')
    grid=inputs['video_grid_thw'];pixel=inputs['pixel_values_videos']
    count=int((inputs['input_ids']==config.video_token_id).sum())
    expected=int(grid.prod(dim=1).sum())//(p.video_processor.merge_size**2)
    assert len(grid)==3 and count==expected and float(pixel.std())>.1
    report['cases'].append({'id':c['id'],'video_grid_thw':grid.tolist(),'video_tokens':count,
        'expected_video_tokens':expected,'pixel_values_shape':list(pixel.shape),
        'pixel_min':float(pixel.min()),'pixel_max':float(pixel.max()),'pixel_std':float(pixel.std())})
assert not torch.cuda.is_initialized()
Path('/out/input-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'cpu_video_payload_check':'passed','cases':len(report['cases'])}))
