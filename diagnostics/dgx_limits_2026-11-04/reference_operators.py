"""Independent dense-rotation and float64 normalization checks for the port."""
import json
from pathlib import Path
import numpy as np
import torch
from wmd.compat.torch_reference import RMSNorm,apply_rotary_pos_emb

rng=np.random.default_rng(195);rows=[]
for dtype,tolerance in [(torch.float32,2e-6),(torch.float16,0.002),(torch.bfloat16,0.02)]:
 x=torch.tensor(rng.normal(size=(2,3,4,10)),device='cuda',dtype=dtype)
 # Expected values use actual quantized input/weights, then float64 arithmetic.
 n=RMSNorm(10,eps=1e-6).cuda().to(dtype)
 with torch.no_grad():n.weight.copy_(torch.linspace(.5,1.5,10,device='cuda',dtype=dtype))
 source=x.double().cpu().numpy();weight=n.weight.detach().double().cpu().numpy()
 expected=source/np.sqrt(np.sum(source**2,axis=-1,keepdims=True)/10+1e-6)*weight
 got=n(x).double().detach().cpu().numpy();error=float(np.max(np.abs(got-expected)))
 assert error<tolerance,(dtype,'RMS',error)
 assert list(n.state_dict())==['weight']
 # Independent 8x8 block rotation, with the final two dimensions untouched.
 angles=rng.normal(size=(3,4));freq=np.concatenate([angles,angles],axis=-1)[:,None,None,:]
 f=torch.tensor(freq,device='cuda',dtype=torch.float32);freq64=f.double().cpu().numpy()
 expected=np.copy(source)
 for j in range(3):
  rotation=np.zeros((8,8));a=freq64[j,0,0,:4]
  for k in range(4):
   rotation[k,k]=rotation[k+4,k+4]=np.cos(a[k]);rotation[k,k+4]=-np.sin(a[k]);rotation[k+4,k]=np.sin(a[k])
  expected[:,j,:,:8]=source[:,j,:,:8]@rotation.T
 out=apply_rotary_pos_emb(x,f,tensor_format='bshd',fused=True)
 rotary_error=float(np.max(np.abs(out.double().cpu().numpy()-expected)))
 assert rotary_error<tolerance,(dtype,'RoPE',rotary_error)
 out_transposed=apply_rotary_pos_emb(x.transpose(0,1),f,tensor_format='sbhd',fused=True)
 assert torch.equal(out,out_transposed.transpose(0,1));assert torch.equal(out[...,8:],x[...,8:])
 rows.append({'dtype':str(dtype),'rms_max_abs_error_vs_float64':error,'rope_max_abs_error_vs_dense_float64':rotary_error,'tolerance':tolerance,'state_keys':['weight'],'layout_and_partial_rotation_exact':True})
result={'passed':True,'scope':'mathematical correctness on quantized inputs; not native TE/kernel or model-output parity','rows':rows}
Path('/outputs/reference-operators.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
