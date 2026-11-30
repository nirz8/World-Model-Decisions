"""Paired saved-case inference. The model sees only legal observations and candidates."""
import json
from pathlib import Path
import numpy as np
import torch
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.candidate_bundle import read_candidate,CAMERAS
from wmd.observation_bundle import read_bundle
from wmd.fixed_forecast import repeated_vector_mean
from wmd.endpoint_oracle import clone,encode_evidence
from cosmos_policy.experiments.robot.cosmos_utils import get_action,get_value_prediction,get_future_images_from_generated_samples,rescale_proprio
from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation

I=Path('/inputs')
O=Path('/out')
def load(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def arr(tensor):return tensor.detach().float().cpu().numpy()
def write(path,obj):
    with path.open('x') as f:json.dump(obj,f,allow_nan=False,indent=2)

@torch.inference_mode()
def main():
    adapter=CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16')
    model,cfg=adapter.model,adapter.cfg
    assert not cfg.mask_current_state_action_for_value_prediction and model.config.state_t==11
    current,manifest=read_bundle(I/'current')
    ledger=json.loads((I/'scores.json').read_text())
    calls=[]
    real_generate=model.generate_samples_from_batch
    def decode(latent,context):
        indices=context['latent_indices']
        output=get_future_images_from_generated_samples(model,latent.clone(),cfg,context['orig_clean_latent_frames'],[0,1,5,6],
            *[indices[k] for k in ('future_wrist_image_latent_idx','future_wrist_image2_latent_idx','future_image_latent_idx','future_image2_latent_idx')],temporal_compression_factor=4)
        return {k:v[0] for k,v in output.items() if v is not None}
    for key in ('195','twenty','196','197'):
        candidate,cm=read_candidate(I/key,manifest['digest'])
        original_encode=model.encode
        captured=[]
        def capture(video):
            encoded=original_encode(video)
            captured.append((video.clone(),encoded.contiguous().float().clone()))
            return encoded
        model.encode=capture
        context=get_action(cfg,model,adapter.stats,prepare_observation(current,flip_images=cfg.flip_images),manifest['instruction'],
            seed=cm['seed'],randomize_seed=False,num_denoising_steps_action=20 if key=='twenty' else 5,generate_future_state_and_value_in_parallel=True)
        model.encode=original_encode
        assert len(captured)==1 and np.array_equal(context['actions'],candidate['actions']) and context['value_prediction']==cm['value']
        assert all(np.array_equal(context['future_image_predictions'][k],candidate[k]) for k in CAMERAS)
        base=context['generated_latent']
        video,encoded=captured[0]
        target=load(I/f'{key}-actual.npz')
        true=target['proprio'];stats=adapter.stats
        targets={k:target[k] for k in CAMERAS}
        work=[r for r in ledger if r['key']==key]
        if key!='twenty':
            work.extend(dict(key=key,forecast='joint',seed=405+i,repeat=i,tag=f'{key}-joint-r{i}') for i in range(3))
        for row in work:
            joint=row['forecast']=='joint';steps=5 if joint else 1
            if joint:
                native=base;pred=context['future_image_predictions'];prop=repeated_vector_mean(arr(native[0,:,6]))
            else:
                archived=load(I/(row['tag']+'-score.npz'))
                native=torch.from_numpy(archived['input']).cuda()
                saved=load(I/(row['tag']+'-pred.npz'));pred={k:saved[k] for k in CAMERAS};prop=saved['normalized_proprio']
                assert torch.equal(base[:,:,:6],native[:,:,:6])
                assert all(np.array_equal(v,pred[k]) for k,v in decode(native,context).items())
                np.testing.assert_array_equal(prop,repeated_vector_mean(arr(native[0,:,6])))
            for condition in ('native','bridge','actual'):
                latent=native
                if condition!='native':
                    images,position=(pred,prop) if condition=='bridge' else (targets,rescale_proprio(true,stats))
                    latent,_,_=encode_evidence(model,video,encoded,native,images,position)
                assert torch.equal(native[:,:,:6],latent[:,:,:6]) and torch.equal(native[:,:,10:],latent[:,:,10:])
                pixels=decode(latent,context)
                image_mae=float(np.mean([np.mean(abs(pixels[k].astype(float)-targets[k].astype(float)))/255 for k in CAMERAS]))
                lo,hi=np.asarray(stats['proprio_min']),np.asarray(stats['proprio_max'])
                phys=lo+(hi-lo)*(repeated_vector_mean(arr(latent[0,:,6])).astype(float)+1)/2
                hand_error=1000*float(np.linalg.norm(phys[2:5]-true[2:5]))
                trace=[]
                def capture_value(batch,**kwargs):
                    assert kwargs['num_steps']==steps and int(batch['num_conditional_frames'])==10 and kwargs['seed']==row['seed']
                    assert torch.equal(kwargs['previous_generated_latent'],latent)
                    result=real_generate(batch,**kwargs)
                    assert torch.isfinite(result).all() and torch.equal(result[:,:,:10],latent[:,:,:10])
                    trace.append(arr(result));return result
                model.generate_samples_from_batch=capture_value
                try:
                    score=get_value_prediction(cfg,model,clone(context['data_batch']),[latent],seed=row['seed'],randomize_seed=False,num_denoising_steps_value=steps)['value_prediction']
                finally:model.generate_samples_from_batch=real_generate
                assert len(trace)==1
                if not joint and condition=='native':
                    assert score==row['value'] and np.array_equal(trace[0],archived['output'])
                tag=row['tag']+'-'+condition
                np.savez_compressed(O/(tag+'.npz'),input=arr(latent),output=trace[0])
                item=dict(key=key,forecast=row['forecast'],seed=row['seed'],condition=condition,tag=tag,value=score,image_mae=image_mae,hand_error_mm=hand_error)
                calls.append(item);write(O/(tag+'.json'),item)
    assert len(calls)==63
    write(O/'completed.json',calls)
main()
