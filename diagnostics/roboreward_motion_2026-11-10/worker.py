"""One CPU payload audit or bounded stateless GPU inference stage."""
import importlib.metadata
import json
import os
from pathlib import Path
import time

import numpy as np
from PIL import Image
import torch
from transformers import AutoConfig, AutoProcessor, Qwen3VLForConditionalGeneration
from wmd.assets import sha256_file
from wmd.roboreward import parse_answer
from wmd.roboreward_motion import validate_public

started = time.monotonic()
mode = os.environ['WMD_MOTION_MODE']
pack = validate_public(json.loads(Path('/inputs/pack.json').read_text()))
config = json.loads(Path('/workspace/configs/roboreward-motion-2026-11-10.json').read_text())
processor = AutoProcessor.from_pretrained('/model',local_files_only=True,trust_remote_code=False,
                                          min_pixels=224*224,max_pixels=224*224)
model_config = AutoConfig.from_pretrained('/model',local_files_only=True,trust_remote_code=False)
report = {'mode':mode,'pack_sha256':sha256_file(Path('/inputs/pack.json')),
          'prompt_sha256':pack['prompt_sha256'],'model':config['model'],
          'versions':{n:importlib.metadata.version(n) for n in ('torch','transformers','tokenizers','accelerate')},
          'video_processor':processor.video_processor.to_dict(),'cases':[]}
if mode == 'infer':
    assert torch.cuda.device_count()==1 and torch.cuda.get_device_capability(0)==(7,0)
    torch.manual_seed(0)
    model = Qwen3VLForConditionalGeneration.from_pretrained('/model',local_files_only=True,
        trust_remote_code=False,dtype=torch.float16,device_map={'':0},attn_implementation='eager')
    model.eval()
    assert next(model.parameters()).dtype==torch.float16
    report.update(device=torch.cuda.get_device_name(0),load_seconds=time.monotonic()-started)
    Path('/out/runtime.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
for index,case in enumerate(pack['cases']):
    videos=[]
    for view in case['views']:
        frames=[]
        for d in view:
            path=Path('/inputs/images')/d['file'];assert sha256_file(path)==d['sha256']
            rgb=np.asarray(Image.open(path).convert('RGB'))
            assert rgb.shape==(224,224,3)
            frames.append(rgb)
        videos.append(np.stack(frames))
    content=[{'type':'video'} for _ in videos]+[{'type':'text','text':pack['prompt']}]
    text=processor.apply_chat_template([{'role':'user','content':content}],tokenize=False,add_generation_prompt=True)
    indices=case['frame_indices'];fps=case['fps'];total=indices[-1]+1
    metadata=[{'fps':fps,'total_num_frames':total,'duration':total/fps,'frames_indices':indices} for _ in videos]
    inputs=processor(text=[text],videos=videos,video_metadata=metadata,
                     do_sample_frames=False,padding=True,return_tensors='pt')
    grid=inputs['video_grid_thw'];pixels=inputs['pixel_values_videos']
    count=int((inputs['input_ids']==model_config.video_token_id).sum())
    expected=int(grid.prod(dim=1).sum())//processor.video_processor.merge_size**2
    assert grid.shape==(3,3) and all(int(x)==2 for x in grid[:,0]) and count==expected
    assert float(pixels.std())>.1 and torch.isfinite(pixels).all()
    audit={'id':case['id'],'video_grid_thw':grid.tolist(),'video_tokens':count,
           'expected_video_tokens':expected,'input_tokens':int(inputs['input_ids'].shape[1]),
           'pixel_range':[float(pixels.min()),float(pixels.max())],
           'pixel_std':float(pixels.std()),'frame_indices':indices,
           'timestamps_seconds':[i/fps for i in indices],
           'distinct_frames_per_view':[len({d['sha256'] for d in v}) for v in case['views']]}
    report['cases'].append(audit)
    if mode=='audit':
        continue
    inputs=inputs.to('cuda:0');t=time.monotonic()
    with torch.inference_mode():
        output=model.generate(**inputs,do_sample=False,max_new_tokens=160,use_cache=True)
    raw=processor.batch_decode(output[:,inputs['input_ids'].shape[1]:],skip_special_tokens=True,
                                clean_up_tokenization_spaces=False)[0]
    try:
        answer,error=parse_answer(raw),None
    except (ValueError,TypeError) as exc:
        answer,error=None,str(exc)
    record=dict(audit,raw=raw,parsed=answer,parse_error=error,model_invoked=True,
                seconds=time.monotonic()-t,new_tokens=output.shape[1]-inputs['input_ids'].shape[1],
                peak_cuda_bytes=torch.cuda.max_memory_allocated(0))
    with Path('/out/'+case['id']+'.json').open('x') as f:
        json.dump(record,f,indent=2);f.write('\n')
    print(json.dumps({'completed':index+1,'of':len(pack['cases']),'id':case['id'],'seconds':record['seconds']}),flush=True)
    del inputs,output
if mode=='audit':
    assert not torch.cuda.is_initialized()
    report['cuda_initialized']=False
    Path('/out/input-audit.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
Path('/out/completed.json').write_text(json.dumps({'requests':len(pack['cases']),
    'seconds':time.monotonic()-started,'pack_sha256':report['pack_sha256']},indent=2)+'\n')
