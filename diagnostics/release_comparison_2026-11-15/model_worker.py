"""Fixed-action future1/20, fixedV20, and same-codec actual-evidence cross."""
import json,os,time,traceback
from pathlib import Path
import numpy as np
import torch
from wmd.assets import sha256_file
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.observation_bundle import read_bundle
from wmd.candidate_bundle import write_candidate,CAMERAS
from wmd.endpoint_oracle import clone,encode_evidence
from wmd.fixed_forecast import repeated_vector_mean
from wmd.grasp_approaches import action_normalization
from wmd.release_comparison import require_protocol,desired_actions,FUTURE_STEPS,FUTURE_SEEDS,VALUE_SEEDS
OUT=Path('/out');start=time.monotonic();mode=os.environ['WMD_RC_MODE'];origin=int(os.environ['WMD_ORIGIN'])
cfg=json.loads(Path('/workspace/configs/release-comparison-2026-11-15.json').read_text());require_protocol(cfg)
assert mode in ('prepare','post') and origin in cfg['origins'];context={};traces=[];scores=[];cases_out={}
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
    if isinstance(x,tuple):return tuple(move(v,device) for v in x)
    return x
try:
    assert sha256_file('/opt/cosmos-policy/cosmos_policy/experiments/robot/cosmos_utils.py')==cfg['installed_cosmos_utils_sha256']
    adapter=CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16');model=adapter.model;c=adapter.cfg
    from cosmos_policy.experiments.robot.cosmos_utils import get_action,get_future_state_prediction,get_value_prediction,get_future_images_from_generated_samples,rescale_proprio,extract_action_chunk_from_latent_sequence,unnormalize_actions
    from cosmos_policy.models.policy_text2world_model import replace_latent_with_action_chunk
    from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
    assert model.config.state_t==11 and model.config.min_num_conditional_frames==5 and not c.mask_current_state_action_for_value_prediction
    generate=model.generate_samples_from_batch;original_encode=model.encode
    def traced(batch,**kwargs):
        n=len(traces)+1;assert n<=(52 if mode=='prepare' else 36)
        before=kwargs.get('previous_generated_latent');frozen=None if before is None else before.clone()
        write(f'request{n:03d}.json',{**context,'call':n,'steps':kwargs['num_steps'],'seed':kwargs['seed'],'conditioning':int(batch['num_conditional_frames'])})
        t=time.monotonic();result=generate(batch,**kwargs);torch.cuda.synchronize();sample=result[0] if isinstance(result,tuple) else result
        data={'output':arr(sample)};row={**context,'call':n,'steps':int(kwargs['num_steps']),'seed':int(kwargs['seed']),'conditioning':int(batch['num_conditional_frames']),
             'seconds':time.monotonic()-t,'finite':bool(torch.isfinite(sample).all()),'peak_allocated_bytes':torch.cuda.max_memory_allocated()}
        if before is not None:
            data['input']=arr(frozen);row.update(previous_unchanged=torch.equal(frozen,before),action_equal=torch.equal(frozen[:,:,5],sample[:,:,5]),
                current_action_prefix_equal=torch.equal(frozen[:,:,:6],sample[:,:,:6]),future_equal=torch.equal(frozen[:,:,6:10],sample[:,:,6:10]))
            assert row['previous_unchanged'] and row['action_equal'] and row['current_action_prefix_equal']
            assert row['conditioning']==(6 if context['kind']=='future' else 10)
            if context['kind']=='value':assert row['future_equal']
        row.update(save(f'call{n:03d}.npz',**data));traces.append(row);write(f'trace{n:03d}.json',row);assert row['finite'];return result
    model.generate_samples_from_batch=traced
    stats={k:np.asarray(adapter.stats[k]).tolist() for k in ('actions_min','actions_max','proprio_min','proprio_max')}
    if mode=='prepare':assert json.loads(Path('/inputs/action-stats.json').read_text())==stats
    write('runtime.json',{'runtime_profile':adapter.runtime_profile,'stats':stats,'mode':mode,'origin':origin,'load_seconds':time.monotonic()-start})
    def decode(latent,r):
        i=r['latent_indices']
        with torch.inference_mode():images=get_future_images_from_generated_samples(model,latent.clone(),c,r['orig_clean_latent_frames'],[0,1,5,6],i['future_wrist_image_latent_idx'],i['future_wrist_image2_latent_idx'],i['future_image_latent_idx'],i['future_image2_latent_idx'],temporal_compression_factor=4)
        return {k:v[0] for k,v in images.items() if v is not None}
    def score(r,latent):
        with torch.inference_mode():v=get_value_prediction(c,model,clone(r['data_batch']),[latent],seed=VALUE_SEEDS[context['repeat']],randomize_seed=False,num_denoising_steps_value=20)
        row={**context,'value':float(v['value_prediction']),'value_seed':VALUE_SEEDS[context['repeat']],'trace_file':traces[-1]['file']};scores.append(row);return row
    pack=json.loads(Path('/inputs/pack.json').read_text());assert set(pack)=={'schema','cases'}
    if mode=='prepare':
        assert pack['schema']=='wmd.release-comparison-source.v1'
        assert all(set(x)=={'id','origin','grasp','observation','input_digest','candidate_order'} for x in pack['cases'])
        cases=[x for x in pack['cases'] if x['origin']==origin];assert len(cases)==2
        for ci,case in enumerate(cases):
            cid=case['id'];obs,m=read_bundle(Path('/inputs/observations')/case['observation']);assert m['digest']==case['input_digest']
            captures=[]
            def capture(video):
                encoded=original_encode(video);captures.append((video.clone(),encoded.contiguous().float().clone()));return encoded
            model.encode=capture;context={'kind':'base','case':cid,'origin':origin}
            with torch.inference_mode():r=get_action(c,model,adapter.stats,prepare_observation(obs,flip_images=c.flip_images),m['instruction'],seed=195,randomize_seed=False,num_denoising_steps_action=5,generate_future_state_and_value_in_parallel=True)
            model.encode=original_encode;assert len(captures)==1;video,encoded=captures[0]
            exact=None
            if origin in (218,219) and ci==0:
                context={'kind':'base_control','case':cid,'origin':origin}
                with torch.inference_mode():r2=get_action(c,model,adapter.stats,prepare_observation(obs,flip_images=c.flip_images),m['instruction'],seed=195,randomize_seed=False,num_denoising_steps_action=5,generate_future_state_and_value_in_parallel=True)
                exact=np.array_equal(r['actions'],r2['actions']) and r['value_prediction']==r2['value_prediction'] and torch.equal(r['generated_latent'],r2['generated_latent']) and all(np.array_equal(r['future_image_predictions'][k],r2['future_image_predictions'][k]) for k in CAMERAS)
                assert exact,'Default duplicate changed'
            with torch.inference_mode():assert torch.equal(original_encode(video).contiguous().float(),encoded)
            torch.save(move({k:r[k] for k in ('generated_latent','orig_clean_latent_frames','data_batch','latent_indices')},'cpu'),OUT/(cid+'-source.pt'))
            source=save(cid+'-source.npz',video=arr(video),clean_encoded=arr(encoded),base=arr(r['generated_latent']))
            original=r['generated_latent'].clone();clean=r['orig_clean_latent_frames'].clone();plans={}
            prop=repeated_vector_mean(arr(original[0,:,6]))
            with torch.inference_mode():probe,pe,qp=encode_evidence(model,video,encoded,original,r['future_image_predictions'],prop)
            assert np.max(abs(repeated_vector_mean(arr(probe[0,:,6]))-arr(qp)[0]))<=1e-6
            for plan in case['candidate_order']:
                desired=np.asarray(desired_actions(plan),dtype=np.float64);normalized=action_normalization(desired,adapter.stats)
                with torch.inference_mode():conditioned=replace_latent_with_action_chunk(original.clone(),torch.from_numpy(normalized).to(original.device)[None],torch.tensor([5],device=original.device))
                assert torch.equal(conditioned[:,:,:5],original[:,:,:5]) and torch.equal(conditioned[:,:,6:],original[:,:,6:])
                with torch.inference_mode():readback=extract_action_chunk_from_latent_sequence(conditioned,(32,7),torch.tensor([5],device=original.device)).float().cpu().numpy()
                physical=unnormalize_actions(readback,adapter.stats)[0];error=float(np.max(abs(physical-desired)));assert error<=1e-6
                cf=save(cid+'-'+plan+'-conditioned.npz',latent=arr(conditioned),actions=physical,desired_actions=desired);futures=[];plan_scores=[]
                for steps in FUTURE_STEPS:
                    for repeat,seed in enumerate(FUTURE_SEEDS):
                        context={'kind':'future','case':cid,'origin':origin,'plan':plan,'future_steps':steps,'repeat':repeat};frozen=conditioned.clone()
                        indices={k:v for k,v in r['latent_indices'].items() if k.startswith('future_')}
                        with torch.inference_mode():fr=get_future_state_prediction(c,model,clone(r['data_batch']),conditioned,r['orig_clean_latent_frames'],**indices,seed=seed,randomize_seed=False,num_denoising_steps_future_state=steps)
                        assert torch.equal(conditioned,frozen) and len(fr['future_state_samples_list'])==1
                        latent=fr['future_state_samples_list'][0];p=repeated_vector_mean(arr(latent[0,:,6]));file=save(f'{cid}-{plan}-f{steps}-r{repeat}.npz',latent=arr(latent),normalized_proprio=p,**fr['future_image_predictions'])
                        futures.append({'future_steps':steps,'repeat':repeat,'future_seed':seed,**file,'trace_file':traces[-1]['file']})
                        context={**context,'kind':'value','evidence':'native_prediction'};sr=score(r,latent);sr['evidence_file']=file;plan_scores.append(sr)
                im=load(OUT/next(x for x in futures if x['future_steps']==1 and x['repeat']==0)['file'])
                cm=write_candidate(OUT/'candidates'/(cid+'-'+plan),{'actions':physical,**{k:im[k] for k in CAMERAS}},m['digest'],195,sum(x['value'] for x in plan_scores if x['future_steps']==1)/3,{**adapter.runtime_profile,'fixed_release_choice':plan,'future_steps_for_card':1,'value_steps':20,'action_roundtrip_max_abs':error})
                plans[plan]={'conditioned':cf,'manifest':cm,'action_roundtrip_max_abs':error,'futures':futures,'scores':plan_scores}
                assert torch.equal(r['generated_latent'],original) and torch.equal(r['orig_clean_latent_frames'],clean)
            cases_out[cid]={'source':source,'source_pt_sha256':sha256_file(OUT/(cid+'-source.pt')),'plans':plans,'default_duplicate_exact':exact,'codec_repeat_exact':True,'codec_prefix_check':True}
        assert len(traces)==(51 if origin in (218,219) else 50) and len(scores)==24
    else:
        assert pack['schema']=='wmd.release-comparison-target.v1'
        assert all(set(x)=={'case','origin','plan','actual_digest','canonical_sha256'} for x in pack['cases'])
        prepared=json.loads(Path('/prepared/completed.json').read_text());assert prepared['status']=='completed' and prepared['origin']==origin
        for cid,details in prepared['cases'].items():
            sourcept=Path('/prepared')/(cid+'-source.pt');assert sha256_file(sourcept)==details['source_pt_sha256']
            r=move(torch.load(sourcept,map_location='cpu',weights_only=True),'cuda');source=load(Path('/prepared')/details['source']['file'])
            video=torch.from_numpy(source['video']).to(**model.tensor_kwargs);encoded=torch.from_numpy(source['clean_encoded']).to('cuda')
            for plan,pdetails in details['plans'].items():
                case=next((x for x in pack['cases'] if x['case']==cid and x['plan']==plan),None)
                if case is None:continue
                path=Path('/prepared')/pdetails['conditioned']['file'];assert sha256_file(path)==pdetails['conditioned']['sha256'];conditioned=torch.from_numpy(load(path)['latent']).to('cuda')
                actual,am=read_bundle(Path('/inputs/actuals')/(cid+'-'+plan));assert am['digest']==case['actual_digest']
                path=Path('/inputs/canonical')/(cid+'-'+plan+'.npz');assert sha256_file(path)==case['canonical_sha256'];target=load(path)
                images={'future_wrist_image':target['robot0_eye_in_hand_image'],'future_image':target['robot0_agentview_left_image'],'future_image2':target['robot0_agentview_right_image']}
                true=np.concatenate([actual[k] for k in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')]);norm=rescale_proprio(true,adapter.stats)
                with torch.inference_mode():oracle,oe,qp=encode_evidence(model,video,encoded,conditioned,images,norm)
                oraclefile=save(cid+'-'+plan+'-oracle.npz',latent=arr(oracle),encoded=arr(oe),normalized_proprio=repeated_vector_mean(arr(oracle[0,:,6])),**decode(oracle,r))
                for repeat in range(3):
                    context={'kind':'value','case':cid,'origin':origin,'plan':plan,'repeat':repeat,'evidence':'actual_endpoint_oracle','future_steps':None}
                    row=score(r,oracle);row['evidence_file']=oraclefile
                for future in pdetails['futures']:
                    path=Path('/prepared')/future['file'];assert sha256_file(path)==future['sha256'];native=load(path)
                    with torch.inference_mode():bridge,be,qp=encode_evidence(model,video,encoded,conditioned,{k:native[k] for k in CAMERAS},native['normalized_proprio'])
                    f=future['future_steps'];repeat=future['repeat'];bf=save(f'{cid}-{plan}-bridge-f{f}-r{repeat}.npz',latent=arr(bridge),encoded=arr(be),normalized_proprio=repeated_vector_mean(arr(bridge[0,:,6])),**decode(bridge,r))
                    context={'kind':'value','case':cid,'origin':origin,'plan':plan,'repeat':repeat,'evidence':'reencoded_prediction','future_steps':f};row=score(r,bridge);row['evidence_file']=bf
        assert len(traces)==9*len([x for x in pack['cases'] if x['origin']==origin])
    assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=cfg['raw_evaluation_bytes_maximum']//8
    write('completed.json',{'status':'completed','mode':mode,'origin':origin,'generation_calls':len(traces),'cases':cases_out,'scores':scores,'seconds':time.monotonic()-start})
except BaseException as exc:
    write('failure.json',{'error':repr(exc),'traceback':traceback.format_exc(),'context':context,'generation_calls':len(traces),'scores':scores,'seconds':time.monotonic()-start});raise
