"""Only archived legal inputs; action-only interventions with common-format scores."""
import json,os,time,traceback
from pathlib import Path
import numpy as np
import torch
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.action_encoding import require_protocol
from wmd.assets import sha256_file
from wmd.candidate_bundle import read_candidate,CAMERAS
from wmd.observation_bundle import read_bundle
from wmd.endpoint_oracle import clone
from wmd.fixed_forecast import validate_public,repeated_vector_mean

OUT=Path('/out');cfg=json.loads(Path('/workspace/configs/action-encoding-2026-11-15.json').read_text());require_protocol(cfg)
origin=int(os.environ['WMD_ORIGIN']);assert origin in cfg['origins'];started=time.monotonic()
pack=validate_public(json.loads(Path('/inputs/pack.json').read_text()));cases=[c for c in pack['cases'] if c['origin']==origin]
context={};traces=[];forecasts=[];scores=[];replays=[];duplicates=[]
def write(name,obj):
    with (OUT/name).open('x') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')
def arr(t):return t.detach().float().cpu().numpy()
def save(name,**arrays):
    np.savez_compressed(OUT/name,**arrays)
    return {'file':name,'sha256':sha256_file(OUT/name)}
try:
    assert sha256_file('/opt/cosmos-policy/cosmos_policy/experiments/robot/cosmos_utils.py')==cfg['installed_cosmos_utils_sha256']
    preflight=json.loads(Path('/variants/report.json').read_text());assert preflight['status']=='completed'
    adapter=CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16');model=adapter.model;c=adapter.cfg
    from cosmos_policy.experiments.robot.cosmos_utils import get_action,get_future_state_prediction,get_value_prediction,extract_action_chunk_from_latent_sequence,unnormalize_actions
    from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
    assert model.config.min_num_conditional_frames==5 and model.config.state_t==11 and not c.mask_current_state_action_for_value_prediction
    stats={k:np.asarray(adapter.stats[k]).tolist() for k in ('actions_min','actions_max','proprio_min','proprio_max')}
    write('runtime.json',{'runtime_profile':adapter.runtime_profile,'stats':stats,'load_seconds':time.monotonic()-started})
    generate=model.generate_samples_from_batch
    def traced(batch,**kwargs):
        n=len(traces)+1;assert n<=(37 if origin in cfg['duplicate_origins'] else 36)
        previous=kwargs['previous_generated_latent'];before=previous.clone()
        write(f'request{n:03d}.json',{**context,'call':n,'steps':kwargs['num_steps'],'seed':kwargs['seed']})
        t=time.monotonic();result=generate(batch,**kwargs);torch.cuda.synchronize()
        assert isinstance(result,torch.Tensor)
        row={**context,'call':n,'steps':int(kwargs['num_steps']),'seed':int(kwargs['seed']),
            'conditioning':int(batch['num_conditional_frames']),'seconds':time.monotonic()-t,
            'finite':bool(torch.isfinite(result).all()),'previous_unchanged':torch.equal(before,previous),
            'prefix_equal':torch.equal(before[:,:,:6],result[:,:,:6]),
            'future_equal':torch.equal(before[:,:,6:10],result[:,:,6:10]),
            'peak_allocated_bytes':torch.cuda.max_memory_allocated(),
            **save(f'call{n:03d}.npz',input=arr(before),output=arr(result))}
        traces.append(row);write(f'trace{n:03d}.json',row)
        assert row['finite'] and row['previous_unchanged'] and row['prefix_equal']
        assert row['conditioning']==(10 if context['kind']=='value' else 6)
        if context['kind']=='value':assert row['future_equal']
        return result
    model.generate_samples_from_batch=traced
    sources={}
    # Reconstruct the official context and VAE placeholders without generating a
    # new proposal: only the archived denoised sample is returned at this hook.
    # This calls the official condition builder but never its denoiser.
    for case in sorted(cases,key=lambda x:x['plan_steps']):
        cid=case['id'];obs,m=read_bundle(Path('/inputs/observations')/case['observation']);assert m['digest']==case['input_digest']
        candidate,cm=read_candidate(Path('/inputs/candidates')/case['candidate'],m['digest']);assert cm['digest']==case['candidate_digest']
        with np.load(Path('/inputs/latents')/(cid+'.npz'),allow_pickle=False) as z:base=torch.from_numpy(z['base']).cuda()
        replay_count=[]
        def replay(batch,**kwargs):
            assert not replay_count and kwargs['return_orig_clean_latent_frames'] and int(batch['num_conditional_frames'])==5
            model._normalize_video_databatch_inplace(batch);model._augment_image_dim_inplace(batch)
            _,clean=model.get_x0_fn_from_batch(batch,1.5,is_negative_prompt=False,skip_vae_encoding=False,return_orig_clean_latent_frames=True)
            replay_count.append(True)
            return base.clone(),clean
        model.generate_samples_from_batch=replay
        with torch.inference_mode():
            r=get_action(c,model,adapter.stats,prepare_observation(obs,flip_images=c.flip_images),m['instruction'],seed=195,
                randomize_seed=False,num_denoising_steps_action=case['plan_steps'],generate_future_state_and_value_in_parallel=True)
        model.generate_samples_from_batch=traced
        assert len(replay_count)==1 and torch.equal(r['generated_latent'],base)
        assert np.array_equal(np.asarray(r['actions']),candidate['actions']) and r['value_prediction']==cm['value']
        assert all(np.array_equal(r['future_image_predictions'][k],candidate[k]) for k in CAMERAS)
        entry=next(x for x in preflight['cases'] if x['id']==cid)
        assert sha256_file(Path('/variants')/entry['file'])==entry['sha256']
        with np.load(Path('/variants')/entry['file'],allow_pickle=False) as z:frames={k:torch.from_numpy(z[k]).cuda() for k in cfg['representations']}
        actions={}
        for name,frame in frames.items():
            latent=base.clone();latent[0,:,5]=frame
            with torch.inference_mode():normalized=extract_action_chunk_from_latent_sequence(latent,(32,7),torch.tensor([5],device='cuda')).float().cpu().numpy()
            actions[name]=unnormalize_actions(normalized,adapter.stats)[0]
            assert np.array_equal(actions[name],candidate['actions']),f'Physical commands differ: {cid}/{name}'
        replays.append({'id':cid,'plan':case['plan_steps'],'context_replay_exact':True,'new_proposal_generations':0,
            'physical_commands_bit_equal':True,'variants':entry})
        sources[case['plan_steps']]=(case,r,base,frames)
    # Both plans are fully admitted before this origin's first new generation.
    for plan in cfg['plans']:
        case,r,base,frames=sources[plan];cid=case['id']
        indices={k:v for k,v in r['latent_indices'].items() if k.startswith('future_')}
        for name in cfg['representations']:
            conditioned=base.clone();conditioned[0,:,5]=frames[name]
            for repeat,seed in enumerate(cfg['future_seeds']):
                context={'kind':'future','id':cid,'origin':origin,'plan':plan,'representation':name,'repeat':repeat}
                with torch.inference_mode():
                    fr=get_future_state_prediction(c,model,clone(r['data_batch']),conditioned,r['orig_clean_latent_frames'],
                        **indices,seed=seed,randomize_seed=False,num_denoising_steps_future_state=cfg['future_steps'])
                assert len(fr['future_state_samples_list'])==1
                latent=fr['future_state_samples_list'][0];future_trace=traces[-1]['file']
                if origin in cfg['duplicate_origins'] and plan==5 and name=='raw' and repeat==0:
                    context={**context,'kind':'duplicate'}
                    with torch.inference_mode():
                        duplicate=get_future_state_prediction(c,model,clone(r['data_batch']),conditioned,r['orig_clean_latent_frames'],
                            **indices,seed=seed,randomize_seed=False,num_denoising_steps_future_state=cfg['future_steps'])
                    assert torch.equal(duplicate['future_state_samples_list'][0],latent),'Exact repeat differs'
                    assert all(np.array_equal(duplicate['future_image_predictions'][k],fr['future_image_predictions'][k]) for k in CAMERAS)
                    duplicates.append({'original_trace':future_trace,'duplicate_trace':traces[-1]['file'],'exact':True})
                filename=f'{cid}-{name}-r{repeat}.npz'
                frow={'id':cid,'origin':origin,'plan':plan,'representation':name,'repeat':repeat,'future_seed':seed,
                    'trace_file':future_trace,**save(filename,normalized_proprio=repeated_vector_mean(arr(latent[0,:,6])),**fr['future_image_predictions'])}
                forecasts.append(frow)
                # Remove direct value sensitivity to the representation under
                # test. Only the future evidence differs between scoring arms.
                scoring=latent.clone();scoring[0,:,5]=frames['command_only']
                assert torch.equal(scoring[:,:,:5],latent[:,:,:5]) and torch.equal(scoring[:,:,6:],latent[:,:,6:])
                context={'kind':'value','id':cid,'origin':origin,'plan':plan,'representation':name,'repeat':repeat}
                with torch.inference_mode():vr=get_value_prediction(c,model,clone(r['data_batch']),[scoring],seed=cfg['value_seeds'][repeat],randomize_seed=False,num_denoising_steps_value=cfg['value_steps'])
                scores.append({**context,'value':float(vr['value_prediction']),'value_seed':cfg['value_seeds'][repeat],'future_file':filename,'trace_file':traces[-1]['file']})
                write(f'progress{len(forecasts):02d}.json',{'forecasts_completed':len(forecasts),'generation_calls':len(traces),'seconds':time.monotonic()-started})
                assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=cfg['maximum_output_bytes']//4
    assert len(forecasts)==18 and len(scores)==18 and len(traces)==(37 if origin in cfg['duplicate_origins'] else 36)
    write('completed.json',{'status':'completed','origin':origin,'generation_calls':len(traces),'forecasts':forecasts,'scores':scores,
        'source_replays':replays,'duplicates':duplicates,'seconds':time.monotonic()-started,'new_simulator_trials':0})
except BaseException as exc:
    write('failure.json',{'error':repr(exc),'traceback':traceback.format_exc(),'context':context,'generation_calls':len(traces),
        'forecasts':forecasts,'scores':scores,'source_replays':replays,'seconds':time.monotonic()-started});raise
