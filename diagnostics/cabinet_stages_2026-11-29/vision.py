"""Frozen Cosmos encoder/codec and action-conditioned forecasts for the cabinet decision."""
import sys
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.endpoint_oracle import clone
from wmd.grasp_approaches import action_normalization
from cosmos_policy.experiments.robot import cosmos_utils as u
from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
from cosmos_policy.models.policy_text2world_model import replace_latent_with_action_chunk


TASK = "open the cabinet door"
KEYS = ("future_wrist_image","future_image","future_image2")
CAMS = ("robot0_eye_in_hand","robot0_agentview_left","robot0_agentview_right")
OUT = Path("/out")


def write(target, **data):
    temp=target.with_suffix(".partial.npz")
    np.savez_compressed(temp,**data)
    temp.replace(target)


def encode(adapter, values, target):
    cfg, model = adapter.cfg, adapter.model
    current = u.prepare_images_for_model(list(values["current"]),cfg)
    future = u.prepare_images_for_model(list(values["future"]),cfg) if "future" in values else current
    blank = np.zeros_like(current[0])
    # This is the same ten-slot temporal codec used for the measured push comparison.
    slots = [blank,*current,blank,blank,*future,blank]
    video = np.concatenate(([blank],np.repeat(slots,4,axis=0)))
    assert video.shape==(41,224,224,3)
    tensor=torch.from_numpy(video.transpose(3,0,1,2).copy())[None].to(**model.tensor_kwargs)/127.5-1.
    encoded=model.encode(tensor).contiguous().float()
    # The strictly start-only export contains copies of the current image in the future slots.
    feature=F.adaptive_avg_pool2d(encoded[0,:,2:5].permute(1,0,2,3),(4,4)).cpu().numpy()
    decoded=u.get_future_images_from_generated_samples(model,encoded,cfg,None,None,7,-1,8,9)
    write(target,feature=feature,decoded=np.stack([decoded[k][0] for k in KEYS]))


def predict(adapter, values, stem):
    model,cfg,stats=adapter.model,adapter.cfg,adapter.stats
    samples=[(p,steps,seed) for p in ("keep","reseat") for steps in (1,5) for seed in (305,306,307)]
    path=lambda p,k,s:OUT/f"{stem}-{p}-d{k}-s{s}.npz"
    if all(path(*a).is_file() for a in samples):
        return
    obs={cam+"_image":rgb[::-1].copy() for cam,rgb in zip(CAMS,values["current"])}
    obs.update({k:values[k] for k in ("robot0_eef_pos","robot0_eef_quat","robot0_gripper_qpos")})
    joint=u.get_action(cfg,model,stats,prepare_observation(obs,flip_images=cfg.flip_images),TASK,
                       seed=195,randomize_seed=False,num_denoising_steps_action=5,
                       generate_future_state_and_value_in_parallel=True)
    base=joint["generated_latent"]
    ids={k:v for k,v in joint["latent_indices"].items() if k.startswith("future_")}
    index=torch.tensor([5],device=base.device)
    for p,k,s in samples:
        target=path(p,k,s)
        if target.exists():
            continue
        cmds=values[p]
        norm=action_normalization(cmds,stats)
        cond=replace_latent_with_action_chunk(base.clone(),torch.from_numpy(norm)[None].to(base.device),index)
        act=u.extract_action_chunk_from_latent_sequence(cond,(32,7),index).float().cpu().numpy()
        error=float(np.max(np.abs(u.unnormalize_actions(act,stats)[0]-cmds)))
        assert error<=1e-6 and torch.equal(cond[:,:,:5],base[:,:,:5])
        result=u.get_future_state_prediction(cfg,model,clone(joint["data_batch"]),cond,joint["orig_clean_latent_frames"],
                                              **ids,seed=s,randomize_seed=False,num_denoising_steps_future_state=k)
        assert torch.equal(result["future_state_samples_list"][0][:,:,:6],cond[:,:,:6])
        images=np.stack([result["future_image_predictions"][key] for key in KEYS])
        assert images.shape==(3,224,224,3) and images.dtype==np.uint8
        write(target,decoded=images,commands=cmds,seed=s,steps=k,error=error)


def main():
    mode,part,parts=sys.argv[1:]
    adapter=CosmosCandidateModel(execution_profile="torch-reference")
    assert TASK in u.t5_text_embeddings_cache
    assert adapter.cfg.flip_images and adapter.cfg.use_jpeg_compression and adapter.cfg.trained_with_image_aug
    with torch.inference_mode():
        inputs=sorted(Path("/inputs").glob("*.npz"))
        assert inputs
        for i,p in enumerate(inputs):
            if i%int(parts)!=int(part):
                continue
            with np.load(p) as z:
                if mode=="encode":
                    if not (OUT/p.name).exists():
                        encode(adapter,z,OUT/p.name)
                else:
                    assert mode=="predict"
                    predict(adapter,z,p.stem)
            print("FINISHED",p.stem,mode,flush=True)


if __name__=="__main__":
    main()
