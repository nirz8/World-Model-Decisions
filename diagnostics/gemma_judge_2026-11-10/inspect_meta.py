"""Diagnose checkpoint inventory using meta tensors only, never model inference."""
import json
from pathlib import Path
import torch
from accelerate import init_empty_weights
from transformers import AutoConfig,Gemma4ForConditionalGeneration

config=AutoConfig.from_pretrained('/model',local_files_only=True)
with init_empty_weights():
    model=Gemma4ForConditionalGeneration(config)
model.tie_weights()
state=model.state_dict()
index=json.loads(Path('/model/model.safetensors.index.json').read_text())
expected=set(index['weight_map'])
report={'parameters':sum(p.numel() for p in model.parameters()),
        'checkpoint_state_elements':sum(state[n].numel() for n in expected if n in state),
        'checkpoint_total_bytes':index['metadata']['total_size'],
        'missing_from_model':sorted(expected-set(state)),
        'extra_in_model':sorted(set(state)-expected),
        'nonmeta_parameters':[(n,str(p.device)) for n,p in model.named_parameters() if p.device.type!='meta'],
        'persistent_buffer_keys':[n for n,_ in model.named_buffers() if n in expected],
        'cuda_initialized':torch.cuda.is_initialized()}
Path('/out/inspection.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
