"""Apply the installed RoboCasa image and temporal VAE input/output paths to recorded RGB."""
from pathlib import Path
import numpy as np
import torch
from wmd.adapters.cosmos import CosmosCandidateModel
from cosmos_policy.experiments.robot.cosmos_utils import prepare_images_for_model,get_future_images_from_generated_samples

out=Path('/out')
adapter=CosmosCandidateModel(execution_profile='torch-reference')
model,cfg=adapter.model,adapter.cfg
assert cfg.flip_images and cfg.use_jpeg_compression and cfg.trained_with_image_aug
assert model.config.state_t==11
keys=('future_wrist_image','future_image','future_image2')
with torch.inference_mode():
    for file in sorted(Path('/inputs').glob('*.npz')):
        with np.load(file) as z:
            # RoboCasa flips each raw frame before the official JPEG and crop.
            initial,future=[prepare_images_for_model([z[f'{time}{i}'][::-1] for i in range(3)],cfg) for time in ('initial','early')]
        blank=np.zeros_like(initial[0])
        slots=[blank,*initial,blank,blank,*future,blank]
        frames=np.concatenate(([blank],np.repeat(slots,4,axis=0)))
        assert frames.shape==(41,224,224,3)
        video=torch.from_numpy(frames.transpose(3,0,1,2).copy())[None].to(**model.tensor_kwargs)/127.5-1.
        encoded=model.encode(video).contiguous().float()
        decoded=get_future_images_from_generated_samples(model,encoded,cfg,None,None,7,-1,8,9)
        arrays={k:decoded[k][0] for k in keys}
        for i,k in enumerate(keys):arrays['canonical_'+k]=future[i]
        np.savez_compressed(out/file.name,**arrays)
        print(file.name,flush=True)
