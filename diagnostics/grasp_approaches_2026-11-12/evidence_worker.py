"""Action-conditioned forecasts sealed before execution; fixed-scorer evidence cross."""
import json,os,time,traceback
from pathlib import Path
import numpy as np
import torch
from wmd.assets import sha256_file
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.observation_bundle import read_bundle
from wmd.candidate_bundle import read_candidate,write_candidate,CAMERAS
from wmd.grasp_approaches import PLANS,ORIGINS,EVIDENCE,require_protocol,edit_actions,action_normalization
from wmd.endpoint_oracle import clone,encode_evidence
from wmd.fixed_forecast import repeated_vector_mean
OUT=Path('/out');start=time.monotonic();mode=os.environ['WMD_APPROACH_MODE'];origin=int(os.environ['WMD_ORIGIN'])
assert mode in ('prepare','post') and origin in ORIGINS
cfg=json.loads(Path('/workspace/configs/grasp-approaches-2026-11-12.json').read_text());require_protocol(cfg)
context={};traces=[];scores=[]
def write(n,x):
    with (OUT/n).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def arr(t):return t.detach().float().cpu().numpy()
def save(n,**x):np.savez_compressed(OUT/n,**x);return {'file':n,'sha256':sha256_file(OUT/n)}
def load(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def move(x,device):
    if isinstance(x,torch.Tensor):return x.to(device)
    if isinstance(x,dict):return {k:move(v,device) for k,v in x.items()}
    if isinstance(x,list):return [move(v,device) for v in x]
    return x
try:
    assert sha256_file(Path('/opt/cosmos-policy/cosmos_policy/experiments/robot/cosmos_utils.py'))==cfg['installed_cosmos_utils_sha256']
    adapter=CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16');model=adapter.model;c=adapter.cfg
    from cosmos_policy.experiments.robot.cosmos_utils import get_action,get_future_state_prediction,get_value_prediction,get_future_images_from_generated_samples,rescale_proprio,extract_action_chunk_from_latent_sequence,unnormalize_actions
    from cosmos_policy.models.policy_text2world_model import replace_latent_with_action_chunk
    from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
    assert model.config.state_t==11 and model.config.min_num_conditional_frames==5 and not c.mask_current_state_action_for_value_prediction
    generate=model.generate_samples_from_batch;original_encode=model.encode
    def traced(batch,**kwargs):
        n=len(traces)+1;assert n<=(25 if mode=='prepare' else 24)
        before=kwargs.get('previous_generated_latent');before_copy=before.clone() if before is not None else None
        write(f'request{n:03d}.json',{**context,'call':n,'steps':kwargs['num_steps'],'seed':kwargs['seed'],'conditioning':int(batch['num_conditional_frames'])})
        t=time.monotonic();result=generate(batch,**kwargs);torch.cuda.synchronize();sample=result[0] if isinstance(result,tuple) else result
        data={'output':arr(sample)};row={**context,'call':n,'steps':kwargs['num_steps'],'seed':kwargs['seed'],'conditioning':int(batch['num_conditional_frames']),
            'seconds':time.monotonic()-t,'finite':bool(torch.isfinite(sample).all()),'peak_allocated_bytes':torch.cuda.max_memory_allocated()}
        if before is not None:
            data['input']=arr(before_copy);row.update(previous_unchanged=torch.equal(before_copy,before),action_equal=torch.equal(before_copy[:,:,5],sample[:,:,5]),future_equal=torch.equal(before_copy[:,:,6:10],sample[:,:,6:10]))
            assert row['previous_unchanged'] and row['action_equal'] and row['conditioning']==(6 if context['kind']=='future' else 10)
            if context['kind']=='value':assert row['future_equal']
        row.update(save(f'call{n:03d}.npz',**data));traces.append(row);write(f'trace{n:03d}.json',row);assert row['finite'];return result
    model.generate_samples_from_batch=traced
    def decode(latent,r):
        i=r['latent_indices']
        with torch.inference_mode():images=get_future_images_from_generated_samples(model,latent.clone(),c,r['orig_clean_latent_frames'],[0,1,5,6],i['future_wrist_image_latent_idx'],i['future_wrist_image2_latent_idx'],i['future_image_latent_idx'],i['future_image2_latent_idx'],temporal_compression_factor=4)
        return {k:v[0] for k,v in images.items() if v is not None}
    def score(r,latent):
        with torch.inference_mode():v=get_value_prediction(c,model,clone(r['data_batch']),[latent],seed=cfg['value_seeds'][context['repeat']],randomize_seed=False,num_denoising_steps_value=20)
        return {'origin':origin,'plan':context['plan'],'evidence':context['evidence'],'repeat':context['repeat'],'value':v['value_prediction'],'value_seed':cfg['value_seeds'][context['repeat']],'trace_file':traces[-1]['file']}
    stats={k:np.asarray(adapter.stats[k]).tolist() for k in ('actions_min','actions_max','proprio_min','proprio_max')}
    write('runtime.json',{'runtime_profile':adapter.runtime_profile,'stats':stats,'mode':mode,'origin':origin})
    if mode=='prepare':
        pack=json.loads(Path('/inputs/pack.json').read_text());assert set(pack)=={'schema','cases'} and pack['schema']=='wmd.grasp-approach-source.v1'
        assert all(set(x)=={'origin','observation','candidate','input_digest','candidate_digest'} for x in pack['cases'])
        case=next(x for x in pack['cases'] if x['origin']==origin)
        obs,m=read_bundle(Path('/inputs/observations')/case['observation']);candidate,cm=read_candidate(Path('/inputs/candidates')/case['candidate'],m['digest'])
        assert m['digest']==case['input_digest'] and cm['digest']==case['candidate_digest']
        context={'kind':'base','origin':origin};captures=[]
        def capture(video):
            encoded=original_encode(video);captures.append((video.clone(),encoded.contiguous().float().clone()));return encoded
        model.encode=capture
        with torch.inference_mode():r=get_action(c,model,adapter.stats,prepare_observation(obs,flip_images=c.flip_images),m['instruction'],seed=195,randomize_seed=False,num_denoising_steps_action=5,generate_future_state_and_value_in_parallel=True)
        model.encode=original_encode
        assert len(captures)==1 and np.array_equal(r['actions'],candidate['actions']) and r['value_prediction']==cm['value']
        assert all(np.array_equal(r['future_image_predictions'][k],candidate[k]) for k in CAMERAS)
        video,encoded=captures[0]
        with torch.inference_mode():assert torch.equal(original_encode(video).contiguous().float(),encoded)
        original=r['generated_latent'].clone();clean=r['orig_clean_latent_frames'].clone()
        torch.save(move({k:r[k] for k in ('generated_latent','orig_clean_latent_frames','data_batch','latent_indices')},'cpu'),OUT/'source.pt')
        source_file=save('source.npz',video=arr(video),clean_encoded=arr(encoded),base=arr(original))
        # Test the already specified same-codec constructor before new conditional answers.
        prop=repeated_vector_mean(arr(original[0,:,6]))
        with torch.inference_mode():probe,probe_encoded,quantized=encode_evidence(model,video,encoded,original,r['future_image_predictions'],prop)
        assert np.max(abs(repeated_vector_mean(arr(probe[0,:,6]))-arr(quantized)[0]))<=1e-6
        plans={}
        for plan in PLANS:
            desired=edit_actions(candidate['actions'],plan)
            if plan=='base':conditioned=original.clone();physical=candidate['actions'].copy();error=0.
            else:
                normalized=action_normalization(desired,adapter.stats)
                with torch.inference_mode():conditioned=replace_latent_with_action_chunk(original.clone(),torch.from_numpy(normalized).to(device=original.device)[None],torch.tensor([5],device=original.device))
                assert torch.equal(conditioned[:,:,:5],original[:,:,:5]) and torch.equal(conditioned[:,:,6:],original[:,:,6:])
                with torch.inference_mode():readback=extract_action_chunk_from_latent_sequence(conditioned,(32,7),torch.tensor([5],device=original.device)).float().cpu().numpy()
                physical=unnormalize_actions(readback,adapter.stats)[0];error=float(np.max(abs(physical-desired)));assert error<=cfg['action_roundtrip_atol']
            conditioned_file=save(plan+'-conditioned.npz',latent=arr(conditioned),actions=physical,desired_actions=desired)
            future_files=[];plan_scores=[]
            for repeat,seed in enumerate(cfg['future_seeds']):
                frozen_conditioned=conditioned.clone()
                context={'kind':'future','origin':origin,'plan':plan,'repeat':repeat}
                indices={k:v for k,v in r['latent_indices'].items() if k.startswith('future_')}
                with torch.inference_mode():fr=get_future_state_prediction(c,model,clone(r['data_batch']),conditioned,r['orig_clean_latent_frames'],**indices,seed=seed,randomize_seed=False,num_denoising_steps_future_state=1)
                assert torch.equal(conditioned,frozen_conditioned),'Future helper mutated the frozen action condition'
                latent=fr['future_state_samples_list'][0];prop=repeated_vector_mean(arr(latent[0,:,6]))
                file=save(f'{plan}-native-r{repeat}.npz',latent=arr(latent),normalized_proprio=prop,**fr['future_image_predictions']);future_files.append(file)
                context={**context,'kind':'value','evidence':'native_prediction'};row={**score(r,latent),'evidence_file':file,'future_seed':seed};plan_scores.append(row);scores.append(row)
            # A candidate's pictures are repeat0; its manifest value is the declared mean score.
            image_data=load(OUT/future_files[0]['file']);name=f'e{origin}-{plan}'
            manifest=write_candidate(OUT/'candidates'/name,{'actions':physical,**{k:image_data[k] for k in CAMERAS}},m['digest'],195,sum(x['value'] for x in plan_scores)/3,
                {**adapter.runtime_profile,'proposal_intervention':plan,'source_candidate_digest':cm['digest'],'future_steps':1,'value_steps':20,'grasp_protocol':'wmd.grasp-approaches.v1'})
            plans[plan]={'candidate':name,'manifest':manifest,'conditioned':conditioned_file,'action_roundtrip_max_abs':error,'future_files':future_files,'scores':plan_scores}
            assert torch.equal(r['generated_latent'],original) and torch.equal(r['orig_clean_latent_frames'],clean)
        assert len(traces)==25 and len(scores)==12
        write('completed.json',{'status':'completed','origin':origin,'generation_calls':25,'plans':plans,'scores':scores,'source':source_file,'source_pt_sha256':sha256_file(OUT/'source.pt'),'exact_base_regeneration':True,'codec_repeat_exact':True,'codec_prefix_check':True,'seconds':time.monotonic()-start})
    else:
        prepared=json.loads(Path('/prepared/completed.json').read_text());assert prepared['status']=='completed' and prepared['origin']==origin
        assert sha256_file(Path('/prepared/source.pt'))==prepared['source_pt_sha256']
        r=move(torch.load('/prepared/source.pt',map_location='cpu',weights_only=True),'cuda');source=load(Path('/prepared')/prepared['source']['file'])
        video=torch.from_numpy(source['video']).to(**model.tensor_kwargs);encoded=torch.from_numpy(source['clean_encoded']).to('cuda')
        pack=json.loads(Path('/inputs/pack.json').read_text());assert set(pack)=={'schema','cases'} and pack['schema']=='wmd.grasp-approach-target.v1'
        assert all(set(x)=={'origin','plan','actual_digest','canonical_sha256'} for x in pack['cases'])
        cases=[x for x in pack['cases'] if x['origin']==origin];assert {x['plan'] for x in cases}==set(PLANS)
        for plan in PLANS:
            details=prepared['plans'][plan];assert sha256_file(Path('/prepared')/details['conditioned']['file'])==details['conditioned']['sha256']
            conditioned=torch.from_numpy(load(Path('/prepared')/details['conditioned']['file'])['latent']).to('cuda');case=next(x for x in cases if x['plan']==plan);cid=f'e{origin}-{plan}'
            actual,am=read_bundle(Path('/inputs/actuals')/cid);assert am['digest']==case['actual_digest']
            path=Path('/inputs/canonical')/(cid+'.npz');assert sha256_file(path)==case['canonical_sha256'];target=load(path)
            images={'future_wrist_image':target['robot0_eye_in_hand_image'],'future_image':target['robot0_agentview_left_image'],'future_image2':target['robot0_agentview_right_image']}
            true=np.concatenate([actual[k] for k in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')]);norm=rescale_proprio(true,adapter.stats)
            with torch.inference_mode():oracle,oe,qp=encode_evidence(model,video,encoded,conditioned,images,norm)
            oracle_file=save(plan+'-oracle.npz',latent=arr(oracle),encoded=arr(oe),normalized_proprio=repeated_vector_mean(arr(oracle[0,:,6])),**decode(oracle,r))
            for repeat,file in enumerate(details['future_files']):
                path=Path('/prepared')/file['file'];assert sha256_file(path)==file['sha256'];native=load(path)
                with torch.inference_mode():bridge,be,qp=encode_evidence(model,video,encoded,conditioned,{k:native[k] for k in CAMERAS},native['normalized_proprio'])
                bridge_file=save(f'{plan}-bridge-r{repeat}.npz',latent=arr(bridge),encoded=arr(be),normalized_proprio=repeated_vector_mean(arr(bridge[0,:,6])),**decode(bridge,r))
                for evidence,latent,artifact in [('reencoded_prediction',bridge,bridge_file),('actual_endpoint_oracle',oracle,oracle_file)]:
                    context={'kind':'value','origin':origin,'plan':plan,'repeat':repeat,'evidence':evidence}
                    scores.append({**score(r,latent),'evidence_file':artifact,'future_seed_applied':False})
        assert len(traces)==24 and len(scores)==24
        write('completed.json',{'status':'completed','origin':origin,'generation_calls':24,'scores':scores,'seconds':time.monotonic()-start})
    assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=cfg['raw_evaluation_bytes_maximum']//4
except BaseException as exc:
    write('failure.json',{'error':repr(exc),'traceback':traceback.format_exc(),'context':context,'generation_calls':len(traces),'scores':scores,'seconds':time.monotonic()-start});raise
