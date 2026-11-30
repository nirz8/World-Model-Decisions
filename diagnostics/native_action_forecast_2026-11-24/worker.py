"""Trace the model network while replaying a single native action with two representations."""
import hashlib
import json
from pathlib import Path
import numpy as np
import torch

from exact_commands import command_tile
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.endpoint_oracle import clone
from wmd.observation_bundle import validate_observation
from cosmos_policy.experiments.robot import cosmos_utils as u
from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation

inp, out = Path('/inputs'), Path('/out')

def array(value):
    return value.detach().float().cpu().numpy()

def digest(value):
    return hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest()

def run():
    adapter = CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16')
    model, cfg = adapter.model, adapter.cfg
    trace = []
    context = {'variant':'joint','seed':195}
    expected = None
    # This hook observes the actual post-mask, post-precision input of the neural network.
    def observe(net,args,kw):
        x = kw['x_B_C_T_H_W']
        mask = kw['condition_video_input_mask_B_C_T_H_W']
        lo = array(mask.amin(dim=(0,1,3,4)))
        hi = array(mask.amax(dim=(0,1,3,4)))
        np.testing.assert_array_equal(lo,hi)
        assert x.shape == (1,16,11,28,28)
        incoming = x[0,:,5]
        row = dict(**context,mask=lo.tolist(),action_sha=digest(array(incoming)),dtype=str(x.dtype),
                   current_sha=digest(array(x[:,:,:5])),future_input_sha=digest(array(x[:,:,6:])),
                   timesteps_sha=digest(array(kw['timesteps_B_T'])))
        if expected is not None:
            nominal = (expected / model.config.sigma_data).to(dtype=x.dtype)
            row['max_network_action_error'] = float((incoming.float()-nominal.float()).abs().max())
            row['expected_action_sha'] = digest(array(nominal))
        trace.append(row)
    handle = model.net.register_forward_pre_hook(observe,with_kwargs=True)
    with np.load(inp/'initial.npz') as z: obs=dict(z)
    validate_observation(obs)
    text=(inp/'instruction.txt').read_text()
    assert text in u.t5_text_embeddings_cache
    cmds=np.load(inp/'commands.npy')
    pin=json.loads((inp/'replay-check.json').read_text())
    with torch.inference_mode():
        joint=u.get_action(cfg,model,adapter.stats,prepare_observation(obs,cfg.flip_images),text,
                           seed=195,randomize_seed=False,num_denoising_steps_action=5,
                           generate_future_state_and_value_in_parallel=True)
        base=joint['generated_latent']
        assert digest(array(base))==pin['joint_latent']
        np.testing.assert_array_equal(joint['actions'],cmds)
        assert all(digest(image)==pin['cameras'][k] for k,image in joint['future_image_predictions'].items())
        np.savez_compressed(out/'joint-195.npz',latent=array(base),**joint['future_image_predictions'])
        rebuilt,admission=command_tile(base[0,:,5],model.config.sigma_data,model.tensor_kwargs['dtype'])
        forms={'native':array(base[0,:,5]),'commands':array(rebuilt)}
        np.savez_compressed(out/'representations.npz',**forms)
        index=torch.tensor([5],device=base.device)
        keys={k:v for k,v in joint['latent_indices'].items() if k.startswith('future_')}
        for variant,frame in forms.items():
            supplied=base.clone()
            supplied[0,:,5]=torch.from_numpy(frame).to(base.device)
            expected=supplied[0,:,5]
            norm=array(u.extract_action_chunk_from_latent_sequence(supplied,(32,7),index))
            np.testing.assert_array_equal(u.unnormalize_actions(norm,adapter.stats)[0],cmds)
            assert torch.equal(supplied[:,:,:5],base[:,:,:5]) and torch.equal(supplied[:,:,6:],base[:,:,6:])
            for seed in (195,305,306,307):
                context={'variant':variant,'seed':seed}
                forecast=u.get_future_state_prediction(cfg,model,clone(joint['data_batch']),supplied,joint['orig_clean_latent_frames'],
                    **keys,seed=seed,randomize_seed=False,num_denoising_steps_future_state=5)
                sample=forecast['future_state_samples_list'][0]
                assert torch.isfinite(sample).all() and torch.equal(sample[:,:,:6],supplied[:,:,:6])
                np.savez_compressed(out/f'{variant}-{seed}.npz',latent=array(sample),**forecast['future_image_predictions'])
                print(variant,seed,flush=True)
    handle.remove()
    (out/'trace.json').write_text(json.dumps(trace,indent=2)+'\n')
    (out/'runtime.json').write_text(json.dumps(dict(profile=adapter.runtime_profile,sigma_data=float(model.config.sigma_data),
        original_joint_exact=True,exact_commands=True,admission=admission,stats={k:np.asarray(adapter.stats[k]).tolist()
        for k in ('proprio_min','proprio_max')},network_forwards=len(trace)),indent=2)+'\n')

if __name__=='__main__':
    run()
