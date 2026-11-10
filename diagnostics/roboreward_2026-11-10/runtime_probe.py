"""CPU-only model/processor check and asset hashes."""
import importlib.metadata
import json
from pathlib import Path
import torch
from transformers import Qwen3VLForConditionalGeneration,AutoProcessor,AutoConfig
from wmd.assets import sha256_file

processor=AutoProcessor.from_pretrained('/model',local_files_only=True,trust_remote_code=False,
                                       min_pixels=224*224,max_pixels=224*224)
config=AutoConfig.from_pretrained('/model',local_files_only=True,trust_remote_code=False)
assert config.architectures==['Qwen3VLForConditionalGeneration']
assert not torch.cuda.is_initialized()
report={'versions':{n:importlib.metadata.version(n) for n in ('torch','transformers','tokenizers','huggingface_hub','accelerate')},
        'cuda_initialized':False,'processor_class':type(processor).__name__,'model_type':config.model_type,
        'assets':{p.name:{'sha256':sha256_file(p),'bytes':p.stat().st_size} for p in Path('/model').iterdir() if p.is_file()}}
Path('/out/runtime.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'cpu_preflight':'passed','files':len(report['assets'])}),flush=True)
