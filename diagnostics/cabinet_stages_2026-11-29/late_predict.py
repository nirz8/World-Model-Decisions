"""Action-conditioned futures with explicit continue and steer command and image provenance."""
import fcntl
from pathlib import Path
import sys

import numpy as np
import torch
from vision import (CAMS,KEYS,OUT,TASK,CosmosCandidateModel,action_normalization,clone,prepare_observation,
                    replace_latent_with_action_chunk,u,write)


def generate(adapter,values,stem):
    cfg,model,stats=adapter.cfg,adapter.model,adapter.stats
    draws=[(option,steps,seed) for option in ("continue","steer") for steps in (1,5) for seed in (305,306,307)]
    target=lambda p,k,s:OUT/f"{stem}-{p}-d{k}-s{s}.npz"
    if all(target(*v).is_file() for v in draws):
        return
    obs={cam+"_image":rgb[::-1].copy() for cam,rgb in zip(CAMS,values["current"])}
    obs.update({k:values[k] for k in ("robot0_eef_pos","robot0_eef_quat","robot0_gripper_qpos")})
    initial=u.get_action(cfg,model,stats,prepare_observation(obs,flip_images=cfg.flip_images),TASK,
                         seed=195,randomize_seed=False,num_denoising_steps_action=5,generate_future_state_and_value_in_parallel=True)
    base=initial["generated_latent"];index=torch.tensor([5],device=base.device)
    ids={k:v for k,v in initial["latent_indices"].items() if k.startswith("future_")}
    for option,steps,seed in draws:
        path=target(option,steps,seed)
        if path.exists():
            continue
        commands=values[option]
        norm=action_normalization(commands,stats)
        condition=replace_latent_with_action_chunk(base.clone(),torch.from_numpy(norm)[None].to(base.device),index)
        replay=u.extract_action_chunk_from_latent_sequence(condition,(32,7),index).float().cpu().numpy()
        err=float(np.abs(u.unnormalize_actions(replay,stats)[0]-commands).max())
        assert err<=1e-6 and torch.equal(base[:,:,:5],condition[:,:,:5])
        prediction=u.get_future_state_prediction(cfg,model,clone(initial["data_batch"]),condition,
                     initial["orig_clean_latent_frames"],**ids,seed=seed,randomize_seed=False,
                     num_denoising_steps_future_state=steps)
        assert torch.equal(condition[:,:,:6],prediction["future_state_samples_list"][0][:,:,:6])
        images=np.stack([prediction["future_image_predictions"][k] for k in KEYS])
        assert images.shape==(3,224,224,3) and images.dtype==np.uint8
        write(path,decoded=images,commands=commands,option=option,steps=steps,seed=seed,error=err)


if __name__=="__main__":
    mode,part,count=sys.argv[1:]
    assert mode=="predict"
    adapter=CosmosCandidateModel(execution_profile="torch-reference")
    assert TASK in u.t5_text_embeddings_cache and adapter.cfg.flip_images and adapter.cfg.use_jpeg_compression
    files=sorted(Path("/inputs").glob("*.npz"),reverse=int(count)==1);assert files
    with torch.inference_mode():
        for i,p in enumerate(files):
            if i%int(count)==int(part):
                with (OUT/(p.stem+".lock")).open("a") as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX)
                    with np.load(p) as obs:
                        generate(adapter,obs,p.stem)
                print("FINISHED",p.stem,flush=True)
