"""Direct TE2.2 versus reference operators on the same GPU/dtype."""
import json,time
from pathlib import Path
import torch
import transformer_engine.pytorch as te
from transformer_engine.pytorch.attention import apply_rotary_pos_emb as native_rope
from wmd.compat.torch_reference import RMSNorm,apply_rotary_pos_emb
start=time.monotonic();torch.manual_seed(73);rows=[]
# Predeclared BF16 absolute-error tolerance .02 from independent reference check.
for width in [128,2048]:
 x=torch.randn((2,17,width),device='cuda',dtype=torch.bfloat16)
 native=te.RMSNorm(width,eps=1e-6,device='cuda',params_dtype=torch.bfloat16)
 ref=RMSNorm(width,eps=1e-6).to(device='cuda',dtype=torch.bfloat16)
 with torch.no_grad():native.weight.uniform_(.5,1.5);ref.weight.copy_(native.weight)
 with torch.inference_mode():a=native(x);b=ref(x)
 error=float((a.float()-b.float()).abs().max());rows.append({'operator':'rms','width':width,'max_abs':error,'absolute_tolerance':.02,'passed':error<=.02})
x=torch.randn((1,257,16,128),device='cuda',dtype=torch.bfloat16);half_freq=torch.randn((257,1,1,64),device='cuda',dtype=torch.float32);freq=torch.cat([half_freq,half_freq],dim=-1)
with torch.inference_mode():
 a=native_rope(x,freq,tensor_format='bshd',fused=True);b=apply_rotary_pos_emb(x,freq,tensor_format='bshd',fused=True)
error=float((a.float()-b.float()).abs().max());rows.append({'operator':'rope','shape':list(x.shape),'max_abs':error,'absolute_tolerance':.02,'passed':error<=.02})
torch.cuda.synchronize();report={'scope':'same-device operator parity only','torch':torch.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(),'rows':rows,'passed':all(x['passed'] for x in rows),'seconds':time.monotonic()-start}
Path('/outputs/operator-parity.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));assert report['passed']
