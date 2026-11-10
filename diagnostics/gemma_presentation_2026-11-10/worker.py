"""One CPU audit or bounded BF16 inference of the frozen presentation pack."""
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import time

import torch
from transformers import AutoProcessor,Gemma4ForConditionalGeneration
from wmd.assets import sha256_file
from wmd.gemma_judge import PROMPT,parse_answer
from wmd.gemma_presentation import STILL_PROMPT,final_guard,payload

started=time.monotonic();mode=os.environ['WMD_PRESENTATION_MODE'];assert mode in ('audit','infer','infer-stills')
config_path=Path('/workspace/configs/gemma-presentation-2026-11-10.json')
cfg=json.loads(config_path.read_text());pack_path=Path('/inputs/pack.json');pack=json.loads(pack_path.read_text())
assert set(pack)=={'schema','prompt_sha256','cases','guards'} and pack['schema']=='wmd.gemma-presentation-input.v1'
assert pack['prompt_sha256']=={k:hashlib.sha256(p.encode()).hexdigest() for k,p in [('video',PROMPT),('stills',STILL_PROMPT)]}
assert len(pack['cases'])==cfg['max_model_requests']==15 and len(pack['guards'])==3
assert len({c['id'] for c in pack['cases']})==15
assert all(set(c)=={'id','condition','views','frame_indices'} for c in pack['cases'])
assert [c['condition'] for c in pack['cases']]==cfg['conditions']*5
assert torch.__version__=='2.7.0+cu126' and md.version('transformers')=='5.5.0'
processor=AutoProcessor.from_pretrained('/model',local_files_only=True,trust_remote_code=False)
report={'pack_sha256':sha256_file(pack_path),'config_sha256':sha256_file(config_path),
        'model':cfg['model'],'processor_image':processor.image_processor.to_dict(),
        'processor_video':processor.video_processor.to_dict(),
        'versions':{n:md.version(n) for n in ('torch','transformers','huggingface_hub','numpy')},
        'guards':[dict(id=c['id'],**final_guard(c['views'],'/inputs/images')) for c in pack['guards']]}
assert all(g['blocked'] and not g['model_invoked'] for g in report['guards'])
gpu=mode!='audit';audits=[]
selected=[c for c in pack['cases'] if c['condition']!='video280'] if mode=='infer-stills' else pack['cases']
if mode=='infer-stills':assert len(selected)==10
if gpu:
    expected=json.loads(Path('/audit/input-audit.json').read_text())
    assert expected['pack_sha256']==report['pack_sha256'] and expected['config_sha256']==report['config_sha256']
    expected={c['id']:c for c in expected['cases']}
    assert torch.cuda.device_count()==3 and all(torch.cuda.get_device_capability(i)==(7,0) for i in range(3))
    torch.manual_seed(0)
    model,info=Gemma4ForConditionalGeneration.from_pretrained('/model',local_files_only=True,trust_remote_code=False,
        dtype=torch.bfloat16,attn_implementation='eager',device_map='auto',
        max_memory={int(k):str(v)+'GiB' for k,v in cfg['max_memory_GiB'].items()},output_loading_info=True)
    model.eval()
    assert set(model.hf_device_map.values())=={0,1,2}
    assert all(p.device.type=='cuda' and p.dtype==torch.bfloat16 for p in model.parameters())
    assert not info.get('unexpected_keys') and not info.get('mismatched_keys')
    assert set(info.get('missing_keys',[]))<=set(model._tied_weights_keys)
    report.update(device_map=model.hf_device_map,loading_info=info,load_seconds=time.monotonic()-started)
    Path('/out/runtime.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
for index,case in enumerate(selected):
    tensors,trace=payload(processor,case,'/inputs/images');assert tensors is not None
    audits.append(trace)
    if not gpu:continue
    assert trace==expected[case['id']],'CPU/GPU input mismatch'
    device=model.get_input_embeddings().weight.device
    inputs={k:v.to(device=device,dtype=torch.bfloat16 if torch.is_floating_point(v) else v.dtype) for k,v in tensors.items()}
    t=time.monotonic()
    with torch.inference_mode():
        prefill=model(**inputs,use_cache=False,logits_to_keep=1,return_dict=True)
        logits=prefill.logits
        numerical={'id':case['id'],'finite':bool(torch.isfinite(logits).all()),
                   'nan':int(torch.isnan(logits).sum()),'inf':int(torch.isinf(logits).sum())}
        Path('/out/'+case['id']+'-numerics.json').write_text(json.dumps(numerical)+'\n')
        assert numerical['finite'],'Nonfinite BF16 prefill logits'
        del logits,prefill
        output=model.generate(**inputs,do_sample=False,max_new_tokens=cfg['model']['max_new_tokens'],use_cache=True,
                              return_dict_in_generate=True,output_scores=True)
    scores_valid=all(not torch.isnan(s).any() and not torch.isposinf(s).any() and torch.isfinite(s).any() for s in output.scores)
    assert scores_valid,'Nonfinite generation scores'
    tail=output.sequences[:,inputs['input_ids'].shape[1]:]
    clean=processor.batch_decode(tail,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0]
    raw=processor.batch_decode(tail,skip_special_tokens=False,clean_up_tokenization_spaces=False)[0]
    try:answer,error=parse_answer(clean),None
    except (ValueError,TypeError) as exc:answer,error=None,str(exc)
    record=dict(trace,raw=raw,clean=clean,parsed=answer,parse_error=error,prefill_finite=True,
                scores_valid=bool(scores_valid),seconds=time.monotonic()-t,new_tokens=int(tail.shape[1]),
                peak_cuda_bytes=[torch.cuda.max_memory_allocated(i) for i in range(3)])
    with Path('/out/'+case['id']+'.json').open('x') as f:json.dump(record,f,indent=2);f.write('\n')
    print(json.dumps({'completed':index+1,'of':len(selected),'id':case['id'],'seconds':record['seconds'],'parse_error':error}),flush=True)
    del inputs,tensors,output
    torch.cuda.empty_cache()
if not gpu:
    assert not torch.cuda.is_initialized()
    report.update(cases=audits,cuda_initialized=False)
    Path('/out/input-audit.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
Path('/out/completed.json').write_text(json.dumps({'requests':len(selected) if gpu else 0,
    'audited_payloads':len(audits),'seconds':time.monotonic()-started,'pack_sha256':report['pack_sha256']},indent=2)+'\n')
