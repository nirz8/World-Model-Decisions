"""CPU import/payload checks or one frozen stateless Gemma video stage."""
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import re
import time

import numpy as np
from PIL import Image
import torch
from transformers import AutoConfig,AutoProcessor,Gemma4ForConditionalGeneration
from wmd.assets import sha256_file
from wmd.gemma_judge import parse_answer,validate_public

started=time.monotonic();mode=os.environ['WMD_GEMMA_MODE']
profile=os.environ.get('WMD_GEMMA_PROFILE','fp16')
dtype=torch.bfloat16 if profile=='bf16-repair' else torch.float16
config=json.loads(Path('/workspace/configs/gemma-judge-2026-11-10.json').read_text())
assert md.version('transformers')=='5.5.0' and torch.__version__=='2.7.0+cu126'
assert '/opt/wmd-gemma/' in __import__('transformers').__file__
processor=AutoProcessor.from_pretrained('/model',local_files_only=True,trust_remote_code=False)
model_config=AutoConfig.from_pretrained('/model',local_files_only=True,trust_remote_code=False)
assert model_config.model_type=='gemma4' and processor.video_processor.max_soft_tokens==70
report={'schema':'wmd.gemma-runtime.v1','mode':mode,'model':dict(config['model'],dtype='bfloat16' if profile=='bf16-repair' else 'float16'),
        'precision_profile':profile,'executed_dtype':str(dtype),'checkpoint_dtype':str(model_config.dtype),
        'versions':{n:md.version(n) for n in ('torch','transformers','huggingface_hub','tokenizers','accelerate','numpy')},
        'processor':processor.video_processor.to_dict(),'model_config_sha256':sha256_file(Path('/model/config.json'))}
if mode=='cpu':
    from accelerate import init_empty_weights
    with init_empty_weights():
        model=Gemma4ForConditionalGeneration(model_config)
    model.tie_weights()
    count=sum(p.numel() for p in model.parameters())
    state=model.state_dict()
    checkpoint=json.loads(Path('/model/model.safetensors.index.json').read_text())
    expected=set(checkpoint['weight_map'])
    # Hub tensor totals include2364 persistent buffer elements, not just parameters.
    assert count==31273086512 and all(p.device.type=='meta' for p in model.parameters())
    assert not expected-set(state) and set(state)-expected=={'lm_head.weight'}
    checkpoint_elements=sum(state[n].numel() for n in expected)
    assert checkpoint_elements==31273088876 and checkpoint_elements*2==checkpoint['metadata']['total_size']
    assert not torch.cuda.is_initialized()
    report.update(meta_parameters=count,checkpoint_elements=checkpoint_elements,persistent_buffer_elements=2364,
                  cuda_initialized=False,model_weights_loaded=False,seconds=time.monotonic()-started)
    Path('/out/cpu-check.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
    print(json.dumps({'cpu_import_meta_check':'passed','meta_parameters':count}));raise SystemExit(0)

pack=validate_public(json.loads(Path('/inputs/pack.json').read_text()))
report.update(pack_sha256=sha256_file(Path('/inputs/pack.json')),prompt_sha256=pack['prompt_sha256'])
gpu_mode=mode!='audit'
if gpu_mode:
    assert torch.cuda.device_count()==3 and all(torch.cuda.get_device_capability(i)==(7,0) for i in range(3))
    torch.manual_seed(0)
    model,load_info=Gemma4ForConditionalGeneration.from_pretrained('/model',local_files_only=True,
        trust_remote_code=False,dtype=dtype,attn_implementation='eager',device_map='auto',
        max_memory={int(k):f'{v}GiB' for k,v in config['max_memory_GiB'].items()},
        output_loading_info=True)
    model.eval()
    assert set(model.hf_device_map.values())=={0,1,2},model.hf_device_map
    assert all(p.device.type=='cuda' and p.dtype==dtype for p in model.parameters())
    assert not load_info.get('unexpected_keys') and not load_info.get('mismatched_keys')
    assert set(load_info.get('missing_keys',[]))<=set(model._tied_weights_keys)
    report.update(device_map=model.hf_device_map,loading_info=load_info,
                  load_seconds=time.monotonic()-started,devices=[torch.cuda.get_device_name(i) for i in range(3)])
    Path('/out/runtime.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
audits=[]
for index,case in enumerate(pack['cases']):
    videos=[];raw_black=[]
    for view in case['views']:
        frames=[]
        for d in view:
            path=Path('/inputs/images')/d['file'];assert sha256_file(path)==d['sha256']
            rgb=np.asarray(Image.open(path).convert('RGB'));assert rgb.shape==(224,224,3)
            frames.append(rgb)
        videos.append(np.stack(frames));raw_black.append([bool(np.all(f==0)) for f in frames])
    content=[{'type':'video'} for _ in videos]+[{'type':'text','text':pack['prompt']}]
    text=processor.apply_chat_template([{'role':'user','content':content}],tokenize=False,
                                        add_generation_prompt=True,enable_thinking=False)
    indices=case['frame_indices'];fps=case['fps'];total=indices[-1]+1
    inputs=processor(text=[text],videos=videos,video_metadata=[{'fps':fps,'total_num_frames':total,
        'duration':total/fps,'frames_indices':indices} for _ in videos],do_sample_frames=False,
        padding=True,return_mm_token_type_ids=True,return_tensors='pt')
    pixel=inputs['pixel_values_videos'];positions=inputs['video_position_ids']
    assert pixel.shape[:2]==(3,8) and positions.shape[:2]==(3,8)
    assert torch.isfinite(pixel).all()
    valid=(positions[...,0]>=0)&(positions[...,1]>=0)
    expected=int((valid.sum(dim=-1)//9).sum())
    tokens=int((inputs['input_ids']==model_config.video_token_id).sum())
    assert expected==tokens and tokens>0
    for v in range(3):
        for t in range(8):
            if raw_black[v][t]:assert torch.all(pixel[v,t][valid[v,t]]==0)
    decoded=processor.tokenizer.decode(inputs['input_ids'][0],skip_special_tokens=False)
    timestamps=re.findall(r'\b\d\d:\d\d\b',decoded)
    expected_times=[f'{int(i/fps//60):02d}:{int(i/fps%60):02d}' for i in indices]*3
    assert timestamps==expected_times
    audit={'id':case['id'],'video_tokens':tokens,'expected_video_tokens':expected,
           'input_tokens':int(inputs['input_ids'].shape[1]),'pixel_shape':list(pixel.shape),
           'position_shape':list(positions.shape),'pixel_range':[float(pixel.min()),float(pixel.max())],
           'raw_black_frames':raw_black,'timestamps':timestamps,
           'input_tensor_sha256':{k:hashlib.sha256(v.numpy().tobytes()).hexdigest() for k,v in inputs.items()}}
    audits.append(audit)
    if mode=='audit':continue
    device=model.get_input_embeddings().weight.device
    inputs={k:v.to(device=device,dtype=dtype if torch.is_floating_point(v) else v.dtype) for k,v in inputs.items()}
    t0=time.monotonic()
    # Check actual prefill logits before generation. No numerical corrections or masking.
    with torch.inference_mode():
        prefill=model(**inputs,use_cache=False,logits_to_keep=1,return_dict=True)
        logits=prefill.logits
        numerical={'id':case['id'],'precision_profile':profile,'dtype':str(logits.dtype),
                   'logit_elements':logits.numel(),'finite_elements':int(torch.isfinite(logits).sum()),
                   'nan_elements':int(torch.isnan(logits).sum()),'inf_elements':int(torch.isinf(logits).sum())}
        with Path('/out/'+case['id']+'-numerics.json').open('x') as f:json.dump(numerical,f,indent=2)
        assert torch.isfinite(logits).all(),'Nonfinite '+str(dtype)+' prefill logits'
        bounds=[float(logits.min()),float(logits.max())];del logits,prefill
        output=model.generate(**inputs,do_sample=False,max_new_tokens=256,use_cache=True,
                              return_dict_in_generate=True,output_scores=True)
    scores_finite=all(not torch.isnan(s).any() and not torch.isposinf(s).any() and torch.isfinite(s).any() for s in output.scores)
    assert scores_finite,'Nonfinite generation scores'
    tail=output.sequences[:,inputs['input_ids'].shape[1]:]
    raw=processor.batch_decode(tail,skip_special_tokens=False,clean_up_tokenization_spaces=False)[0]
    clean=processor.batch_decode(tail,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0]
    try:answer,error=parse_answer(clean),None
    except (ValueError,TypeError) as exc:answer,error=None,str(exc)
    record=dict(audit,precision_profile=profile,raw=raw,clean=clean,parsed=answer,parse_error=error,
        prefill_logits_finite=True,prefill_logits_range=bounds,generation_scores_valid=bool(scores_finite),
        seconds=time.monotonic()-t0,new_tokens=int(tail.shape[1]),
        peak_cuda_bytes=[torch.cuda.max_memory_allocated(i) for i in range(3)])
    with Path('/out/'+case['id']+'.json').open('x') as f:json.dump(record,f,indent=2);f.write('\n')
    print(json.dumps({'completed':index+1,'of':len(pack['cases']),'id':case['id'],'parse_error':error,
                      'seconds':record['seconds']}),flush=True)
    del inputs,output
if mode=='audit':
    assert not torch.cuda.is_initialized()
    report.update(cases=audits,cuda_initialized=False)
    Path('/out/input-audit.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
Path('/out/completed.json').write_text(json.dumps({'requests':len(pack['cases']),
    'pack_sha256':report['pack_sha256'],'seconds':time.monotonic()-started},indent=2)+'\n')
