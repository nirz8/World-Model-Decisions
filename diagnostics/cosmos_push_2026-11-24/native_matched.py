"""Same five-step Cosmos forecast on archived CoffeeSetupMug action pairs."""
import sys
from pathlib import Path
import numpy as np
import torch
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.observation_bundle import validate_observation
from wmd.endpoint_oracle import clone
from wmd.grasp_approaches import action_normalization
from wmd.fixed_forecast import repeated_vector_mean
from cosmos_policy.experiments.robot import cosmos_utils as u
from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
from cosmos_policy.models.policy_text2world_model import replace_latent_with_action_chunk

a=CosmosCandidateModel(execution_profile='torch-reference');m,c=a.model,a.cfg
inp=Path('/inputs');out=Path('/out');text=(inp/'instruction.txt').read_text()
assert text=='pick the mug from the counter and place it under the coffee machine dispenser' and text in u.t5_text_embeddings_cache
lo,hi=[np.asarray(a.stats[k]) for k in ('proprio_min','proprio_max')]
with torch.inference_mode():
    for o in range(218+int(sys.argv[1])-2,222,2):
        with np.load(inp/f'{o}.npz') as z:obs=dict(z)
        validate_observation(obs)
        r=u.get_action(c,m,a.stats,prepare_observation(obs,c.flip_images),text,seed=195,randomize_seed=False,num_denoising_steps_action=5,generate_future_state_and_value_in_parallel=True)
        base=r['generated_latent'];idx=torch.tensor([5],device=base.device)
        keys={k:v for k,v in r['latent_indices'].items() if k.startswith('future_')}
        for plan in ('side_minus','side_plus'):
            cmds=np.load(inp/f'{o}-{plan}.npy')
            cond=replace_latent_with_action_chunk(base.clone(),torch.from_numpy(action_normalization(cmds,a.stats)).to(base.device)[None],idx)
            readback=u.extract_action_chunk_from_latent_sequence(cond,(32,7),idx).float().cpu().numpy()
            diff=float(np.max(abs(u.unnormalize_actions(readback,a.stats)[0]-cmds)));assert diff<=1e-6
            for s in (305,306,307):
                v=u.get_future_state_prediction(c,m,clone(r['data_batch']),cond,r['orig_clean_latent_frames'],**keys,seed=s,randomize_seed=False,num_denoising_steps_future_state=5)
                lat=v['future_state_samples_list'][0];assert torch.equal(lat[:,:,:6],cond[:,:,:6])
                prop=repeated_vector_mean(lat[0,:,6].float().cpu().numpy())
                hand=(.5*(prop+1)*(hi-lo)+lo)[2:5]
                np.savez_compressed(out/f'{o}-{plan}-{s}.npz',hand=hand,command_error=diff,**v['future_image_predictions'])
                print(o,plan,s,flush=True)
