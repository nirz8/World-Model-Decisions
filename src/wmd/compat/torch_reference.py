"""Unfused reference operators for a declared Cosmos compatibility experiment.

RMS normalization and split-half RoPE follow their mathematical definitions.
Compared with TE2.2's published layouts/formula; fused-kernel numerical parity
is NOT established. Only one-device inference layouts are implemented.
"""
import os
import torch
from torch import nn

def reference_dtype():
 name=os.environ.get('WMD_REFERENCE_DTYPE')
 if name not in {'float32','float16','bfloat16'}:
  raise RuntimeError('Explicit WMD_REFERENCE_DTYPE required for patched reference source')
 return getattr(torch,name)

class RMSNorm(nn.Module):
 def __init__(self,hidden_size,eps=1e-6):
  super().__init__();self.eps=eps;self.weight=nn.Parameter(torch.ones(hidden_size))
 def reset_parameters(self):nn.init.ones_(self.weight)
 def forward(self,x):
  promoted=x.to(torch.float64 if x.dtype==torch.float64 else torch.float32)
  normalized=promoted*torch.rsqrt(torch.mean(promoted.square(),dim=-1,keepdim=True)+self.eps)
  return (normalized*self.weight.to(promoted.dtype)).to(x.dtype)

def apply_rotary_pos_emb(t,freqs,tensor_format='sbhd',fused=False,cu_seqlens=None,cp_size=1,cp_rank=0):
 if tensor_format not in {'bshd','sbhd'} or cu_seqlens is not None or cp_size!=1 or cp_rank!=0:
  raise NotImplementedError('Reference RoPE supports non-packed, single-device inference only')
 if t.ndim!=4 or freqs.ndim!=4 or tuple(freqs.shape[1:3])!=(1,1):raise ValueError('Unexpected RoPE layout')
 length=t.shape[1 if tensor_format=='bshd' else 0];width=freqs.shape[-1]
 if width%2 or width>t.shape[-1] or freqs.shape[0]<length:raise ValueError('Invalid RoPE dimensions')
 angle=freqs[:length]
 if tensor_format=='bshd':angle=angle.transpose(0,1)
 # Float32 intermediates also avoid lower-precision elementwise accumulation.
 work_dtype=torch.float64 if t.dtype==torch.float64 else torch.float32
 a,b=t[...,:width].to(work_dtype).chunk(2,dim=-1)
 rotated=torch.cat([-b,a],dim=-1)
 active=t[...,:width].to(work_dtype)*angle.to(work_dtype).cos()+rotated*angle.to(work_dtype).sin()
 return torch.cat([active.to(t.dtype),t[...,width:]],dim=-1)
