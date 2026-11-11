"""Declared same-codec future substitution; no outcome labels or object state."""
import copy
def clone(x):
    import torch
    if isinstance(x,torch.Tensor):return x.clone()
    if isinstance(x,dict):return {k:clone(v) for k,v in x.items()}
    if isinstance(x,list):return [clone(v) for v in x]
    if isinstance(x,tuple):return tuple(clone(v) for v in x)
    return copy.deepcopy(x)
def pixel_slice(latent_index):
    if latent_index not in (7,8,9):raise ValueError('Only three future camera slots allocated')
    start=1+4*(latent_index-1);return slice(start,start+4)
def encode_evidence(model,video,clean_encoded,base_latent,images,normalized_proprio):
    import numpy as np
    import torch
    from cosmos_policy.models.policy_text2world_model import replace_latent_with_proprio
    cameras={'future_wrist_image':7,'future_image':8,'future_image2':9}
    if set(images)!=set(cameras) or video.shape!=(1,3,41,224,224):raise ValueError('Unexpected evidence geometry')
    modified=video.clone()
    for k,i in cameras.items():
        image=np.asarray(images[k]);assert image.shape==(224,224,3) and image.dtype==np.uint8
        # Match upstream normalization order, including its BF16 rounding.
        pixels=torch.from_numpy(np.ascontiguousarray(image.transpose(2,0,1))).to(**model.tensor_kwargs)/127.5-1.0
        modified[:,:,pixel_slice(i)]=pixels[None,:,None]
    encoded=model.encode(modified).contiguous().float()
    assert torch.isfinite(encoded).all() and torch.equal(encoded[:,:,:7],clean_encoded[:,:,:7]),'VAE future changes past encoding'
    p=np.asarray(normalized_proprio,dtype=np.float32);assert p.shape==(9,) and np.isfinite(p).all()
    prop=torch.from_numpy(p).reshape(1,9).to(**model.tensor_kwargs)
    composite=replace_latent_with_proprio(base_latent.clone(),prop,torch.tensor([6],device=base_latent.device))
    composite[:,:,7:10]=encoded[:,:,7:10]
    assert torch.equal(composite[:,:,:6],base_latent[:,:,:6]),'Evidence constructor changed current/action prefix'
    return composite,encoded,prop
