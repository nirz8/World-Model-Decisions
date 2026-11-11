"""Released conditional helpers, instrumented without altering their tensors."""
import copy
import hashlib
import json
import os
from pathlib import Path
import time
import traceback
import numpy as np
import torch
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.assets import sha256_file
from wmd.candidate_bundle import read_candidate
from wmd.observation_bundle import read_bundle
from wmd.fixed_forecast import require_protocol,validate_public,repeated_vector_mean

OUT=Path('/out');CFG=json.loads(Path('/workspace/configs/fixed-action-forecast-2026-11-11.json').read_text())
require_protocol(CFG)
pack=validate_public(json.loads(Path('/inputs/pack.json').read_text()))
origin=int(os.environ['WMD_ORIGIN']);assert origin in CFG['origins']
cases=[c for c in pack['cases'] if c['origin']==origin];assert len(cases)==2
start=time.monotonic();traces=[];scores=[];future_rows=[];bases=[];context={}
def write(name,obj):
    with (OUT/name).open('x') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')
def array(t):return t.detach().float().cpu().numpy()
def tensor_hash(t):return hashlib.sha256(array(t).tobytes()).hexdigest()
def clone(x):
    if isinstance(x,torch.Tensor):return x.clone()
    if isinstance(x,dict):return {k:clone(v) for k,v in x.items()}
    if isinstance(x,list):return [clone(v) for v in x]
    if isinstance(x,tuple):return tuple(clone(v) for v in x)
    return copy.deepcopy(x)
def tree_hash(x):
    if isinstance(x,torch.Tensor):return {'shape':list(x.shape),'dtype':str(x.dtype),'sha256':tensor_hash(x)}
    if isinstance(x,dict):return {k:tree_hash(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)):return [tree_hash(v) for v in x]
    if isinstance(x,np.ndarray):return {'shape':list(x.shape),'sha256':hashlib.sha256(x.tobytes()).hexdigest()}
    return repr(x)
try:
    src=Path('/opt/cosmos-policy/cosmos_policy/experiments/robot/cosmos_utils.py')
    assert sha256_file(src)==CFG['installed_cosmos_utils_sha256']
    adapter=CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16')
    model=adapter.model;cfg=adapter.cfg
    from cosmos_policy.experiments.robot.cosmos_utils import get_action,get_future_state_prediction,get_value_prediction,rescale_proprio
    from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
    from cosmos_policy.models.policy_text2world_model import replace_latent_with_proprio
    assert model.config.min_num_conditional_frames==5 and model.config.state_t==11
    assert cfg.mask_current_state_action_for_value_prediction is False
    write('runtime.json',{'runtime_profile':adapter.runtime_profile,'model_min_conditional_frames':5,'state_t':11,
         'value_current_action_mask':False,'load_seconds':time.monotonic()-start,'stats':{k:np.asarray(adapter.stats[k]).tolist() for k in ('proprio_min','proprio_max')}})
    original_generate=model.generate_samples_from_batch
    def traced(batch,**kwargs):
        n=len(traces)+1;assert n<=38
        previous=kwargs.get('previous_generated_latent');before=previous.clone() if previous is not None else None
        write(f'request{n:03d}.json',{**context,'call':n,'num_steps':int(kwargs['num_steps']),'seed':int(kwargs['seed']),
              'num_conditional_frames':int(batch['num_conditional_frames'])})
        t=time.monotonic()
        result=original_generate(batch,**kwargs)
        sample=result[0] if isinstance(result,tuple) else result
        torch.cuda.synchronize()
        row={**context,'call':n,'num_steps':int(kwargs['num_steps']),'seed':int(kwargs['seed']),
             'num_conditional_frames':int(batch['num_conditional_frames']),'skip_vae_encoding':bool(kwargs.get('skip_vae_encoding',False)),
             'seconds':time.monotonic()-t,'dtype':str(sample.dtype),'finite':bool(torch.isfinite(sample).all()),
             'file':f'call{n:03d}.npz','peak_allocated_bytes':torch.cuda.max_memory_allocated()}
        saved={'output':array(sample)}
        if before is not None:
            saved['input']=array(before)
            row.update(previous_unchanged=torch.equal(before,previous),action_equal=torch.equal(before[:,:,5],sample[:,:,5]),
                       future_equal=torch.equal(before[:,:,6:10],sample[:,:,6:10]))
        np.savez_compressed(OUT/row['file'],**saved);row['sha256']=sha256_file(OUT/row['file'])
        traces.append(row);write(f'trace{n:03d}.json',row)
        assert row['finite'],'Nonfinite conditional sample'
        if before is not None:
            assert row['previous_unchanged'],'Source latent mutated'
            assert row['action_equal'],'Fixed action frame changed'
            assert row['num_conditional_frames']==(6 if context['kind']=='future' else 10)
            if context['kind']=='value':assert row['future_equal'],'Fixed future frames changed'
        return result
    model.generate_samples_from_batch=traced
    regenerated={}
    # Complete both exact proposal controls before any autoregressive call.
    for case in sorted(cases,key=lambda x:x['plan_steps']):
        obs,m=read_bundle(Path('/inputs/observations')/case['observation']);assert m['digest']==case['input_digest']
        candidate,cm=read_candidate(Path('/inputs/candidates')/case['candidate'],m['digest']);assert cm['digest']==case['candidate_digest']
        context={'kind':'base','id':case['id'],'origin':origin,'plan_steps':case['plan_steps']}
        with torch.inference_mode():
            r=get_action(cfg,model,adapter.stats,prepare_observation(obs,flip_images=cfg.flip_images),m['instruction'],
                 seed=195,randomize_seed=False,num_denoising_steps_action=case['plan_steps'],generate_future_state_and_value_in_parallel=True)
        assert np.array_equal(np.asarray(r['actions']),candidate['actions']),'Regenerated actions differ'
        assert r['value_prediction']==cm['value'],'Regenerated joint value differs'
        assert all(np.array_equal(r['future_image_predictions'][k],candidate[k]) for k in r['future_image_predictions']),'Regenerated images differ'
        assert r['latent_indices']['action_latent_idx']==5 and r['latent_indices']['future_proprio_latent_idx']==6
        bases.append({**context,'exact_actions_images_value':True,'value':r['value_prediction'],'trace_file':traces[-1]['file']})
        regenerated[case['plan_steps']]=r
    # Validate the declared repeated-vector inverse on official injection.
    r=regenerated[5];known=torch.tensor(np.asarray(r['proprio']),device='cuda',dtype=r['generated_latent'].dtype).reshape(1,9)
    injected=replace_latent_with_proprio(torch.zeros_like(r['generated_latent']),known,torch.tensor([6],device='cuda'))
    recovered=repeated_vector_mean(array(injected[0,:,6]));roundtrip=float(np.max(np.abs(recovered-array(known)[0])))
    write('decoder-check.json',{'normalized_roundtrip_max_error':roundtrip,'reference':'official-injection dtype quantized input'})
    assert roundtrip<=CFG['roundtrip_normalized_proprio_tolerance']
    for case in sorted(cases,key=lambda x:x['plan_steps']):
        r=regenerated[case['plan_steps']];base_hash=tensor_hash(r['generated_latent']);batch_hash=tree_hash(r['data_batch']);clean_hash=tensor_hash(r['orig_clean_latent_frames'])
        indices={k:v for k,v in r['latent_indices'].items() if k.startswith('future_')}
        for f in CFG['future_steps']:
            for repeat,seed in enumerate(CFG['future_seeds']):
                context={'kind':'future','id':case['id'],'origin':origin,'plan_steps':case['plan_steps'],'future_steps':f,'repeat':repeat}
                with torch.inference_mode():
                    fr=get_future_state_prediction(cfg,model,clone(r['data_batch']),r['generated_latent'],r['orig_clean_latent_frames'],
                         **indices,seed=seed,randomize_seed=False,num_denoising_steps_future_state=f)
                assert len(fr['future_state_samples_list'])==1
                latent=fr['future_state_samples_list'][0];future_hash=tensor_hash(latent)
                filename=f"{case['id']}-f{f}-r{repeat}.npz"
                np.savez_compressed(OUT/filename,**fr['future_image_predictions'],normalized_proprio=repeated_vector_mean(array(latent[0,:,6])))
                future_rows.append({**context,'seed':seed,'file':filename,'sha256':sha256_file(OUT/filename),'trace_file':traces[-1]['file']})
                for v in CFG['value_steps']:
                    context={**context,'kind':'value','value_steps':v}
                    with torch.inference_mode():
                        vr=get_value_prediction(cfg,model,clone(r['data_batch']),[latent],seed=CFG['value_seeds'][repeat],randomize_seed=False,num_denoising_steps_value=v)
                    assert tensor_hash(latent)==future_hash,'Frozen future source changed'
                    scores.append({**context,'value':vr['value_prediction'],'seed':CFG['value_seeds'][repeat],'future_seed':seed,'trace_file':traces[-1]['file']})
                assert tensor_hash(r['generated_latent'])==base_hash and tree_hash(r['data_batch'])==batch_hash and tensor_hash(r['orig_clean_latent_frames'])==clean_hash
                assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=CFG['output_limit_bytes']//4
    assert len(traces)==38 and len(scores)==24 and len(future_rows)==12
    write('completed.json',{'status':'completed','origin':origin,'base_controls':bases,'future_predictions':future_rows,'scores':scores,
         'generation_calls':len(traces),'seconds':time.monotonic()-start,'structural_gate_passed':True})
except Exception as exc:
    write('failure.json',{'status':'failed','origin':origin,'error':repr(exc),'traceback':traceback.format_exc(),
         'context':context,'generation_calls_completed':len(traces),'base_controls':bases,'future_predictions':future_rows,'scores':scores,'seconds':time.monotonic()-start})
    raise
