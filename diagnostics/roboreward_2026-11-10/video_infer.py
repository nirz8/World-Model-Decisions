"""One stateless saved-image stage; no private labels or simulator inputs."""
import importlib.metadata
import json
from pathlib import Path
import time

import torch
from PIL import Image
from transformers import AutoProcessor, Qwen3VLForConditionalGeneration
from wmd.assets import sha256_file
from wmd.roboreward_video import validate_public
from wmd.roboreward import parse_answer

started = time.monotonic()
pack = validate_public(json.loads(Path('/inputs/pack.json').read_text()))
config = json.loads(Path('/workspace/configs/roboreward-2026-11-10.json').read_text())
assert torch.cuda.device_count() == 1 and torch.cuda.get_device_capability(0) == (7,0)
assert config['model']['dtype'] == 'float16' and config['model']['attention'] == 'eager'
torch.manual_seed(0)
processor = AutoProcessor.from_pretrained('/model',local_files_only=True,trust_remote_code=False,
                                          min_pixels=224*224,max_pixels=224*224)
model = Qwen3VLForConditionalGeneration.from_pretrained('/model',local_files_only=True,
    trust_remote_code=False,dtype=torch.float16,device_map={'':0},attn_implementation='eager')
model.eval()
assert next(model.parameters()).dtype == torch.float16
report = {'schema':'wmd.roboreward-runtime.v1','model':config['model'],
          'versions':{n:importlib.metadata.version(n) for n in
                      ('torch','transformers','tokenizers','huggingface_hub','accelerate')},
          'device':torch.cuda.get_device_name(0),'capability':list(torch.cuda.get_device_capability(0)),
          'prompt_sha256':pack['prompt_sha256'],'pack_sha256':sha256_file(Path('/inputs/pack.json')),
          'config_sha256':sha256_file(Path('/model/config.json')),
          'processor':processor.image_processor.to_dict(), 'load_seconds':time.monotonic()-started}
Path('/out/runtime.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
for index,case in enumerate(pack['cases']):
    content, images = [], []
    for item in case['target']:
        path=Path('/inputs/images')/item['file']
        assert sha256_file(path)==item['sha256']
        image=Image.open(path).convert('RGB')
        assert image.size==(224,224)
        images.append(image)
        content.append({'type':'video'})
    # Blank evidence is rejected by the wrapper; no pretend model inference.
    import numpy as np
    if all(np.asarray(im).max()==np.asarray(im).min()==0 for im in images):
        raw=json.dumps({'score':None,'tilted':'unclear','reason':'Input guard: all views black; model not invoked.'})
        record={'id':case['id'],'raw':raw,'parsed':parse_answer(raw),'parse_error':None,
                'model_invoked':False,'seconds':0.0,'new_tokens':0}
        with Path('/out/'+case['id']+'.json').open('x') as f:json.dump(record,f,indent=2)
        print(json.dumps({'completed':index+1,'of':len(pack['cases']),'input_guard':'black'}),flush=True)
        continue
    content.append({'type':'text','text':pack['prompt']})
    text = processor.apply_chat_template([{'role':'user','content':content}],
                                          tokenize=False,add_generation_prompt=True)
    inputs = processor(text=[text],videos=[np.stack([np.asarray(im),np.asarray(im)]) for im in images],
        video_metadata=[{'fps':1.0,'total_num_frames':2,'duration':2.0,'frames_indices':[0,1]} for _ in images],
        do_sample_frames=False,padding=True,return_tensors='pt').to('cuda:0')
    t = time.monotonic()
    with torch.inference_mode():
        output = model.generate(**inputs,do_sample=False,max_new_tokens=160,use_cache=True)
    raw = processor.batch_decode(output[:,inputs['input_ids'].shape[1]:],skip_special_tokens=True,
                                  clean_up_tokenization_spaces=False)[0]
    try:
        answer,error = parse_answer(raw),None
    except (ValueError,TypeError) as exc:
        answer,error = None,str(exc)
    record = {'id':case['id'],'model_invoked':True,'raw':raw,'parsed':answer,'parse_error':error,
              'seconds':time.monotonic()-t,'input_tokens':inputs['input_ids'].shape[1],
              'video_grid_thw':inputs['video_grid_thw'].cpu().tolist(),
              'new_tokens':output.shape[1]-inputs['input_ids'].shape[1],
              'peak_cuda_bytes':torch.cuda.max_memory_allocated(0)}
    with Path('/out/'+case['id']+'.json').open('x') as f:
        json.dump(record,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'completed':index+1,'of':len(pack['cases']),'id':case['id'],
                      'parse_error':error,'seconds':record['seconds']}),flush=True)
    del inputs,output
Path('/out/completed.json').write_text(json.dumps({'requests':len(pack['cases']),
    'seconds':time.monotonic()-started,'pack_sha256':report['pack_sha256'],
    'peak_cuda_bytes':torch.cuda.max_memory_allocated(0)},indent=2)+'\n')
