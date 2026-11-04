"""Small direct dtype/kernel measurements; does not certify Cosmos compatibility."""
import json,time,traceback
from pathlib import Path
import torch
import torch.nn.functional as F

torch.manual_seed(195)
result={'torch':torch.__version__,'cuda':torch.version.cuda,'device':torch.cuda.get_device_name(),
 'capability':torch.cuda.get_device_capability(),'compiled_arches':torch.cuda.get_arch_list(),
 'native_bf16':torch.cuda.is_bf16_supported(including_emulation=False),'emulated_bf16':torch.cuda.is_bf16_supported(), 'checks':[]}
for dtype in [torch.float32,torch.float16,torch.bfloat16]:
 for kind in ['matmul','conv3d','sdpa']:
  row={'dtype':str(dtype),'kind':kind};torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats()
  try:
   start=time.monotonic()
   with torch.inference_mode():
    if kind=='matmul':
     x=torch.randn(512,512,device='cuda',dtype=dtype);y=x@x.T
    elif kind=='conv3d':
     x=torch.randn(1,16,3,28,28,device='cuda',dtype=dtype);weight=torch.randn(32,16,3,3,3,device='cuda',dtype=dtype);y=F.conv3d(x,weight,padding=1)
    else:
     x=torch.randn(1,16,1024,128,device='cuda',dtype=dtype);y=F.scaled_dot_product_attention(x,x,x)
    torch.cuda.synchronize();assert torch.isfinite(y).all()
   row.update(ok=True,seconds=time.monotonic()-start,peak_bytes=torch.cuda.max_memory_allocated(),shape=list(y.shape))
  except Exception as e:row.update(ok=False,error=type(e).__name__+': '+str(e))
  result['checks'].append(row)
Path('/outputs/torch-kernels.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
