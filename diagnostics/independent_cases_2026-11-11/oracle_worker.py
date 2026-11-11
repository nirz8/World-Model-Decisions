"""Fixed scorer with native, same-codec predicted and legal actual futures."""
import hashlib,json,os,time,traceback
from pathlib import Path
import numpy as np
import torch
from wmd.assets import sha256_file
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.observation_bundle import read_bundle
from wmd.candidate_bundle import read_candidate
from wmd.independent_cases import require_protocol,EVIDENCE
from wmd.endpoint_oracle import clone,encode_evidence
from wmd.fixed_forecast import repeated_vector_mean
OUT=Path('/out');start=time.monotonic();mode=os.environ['WMD_EVIDENCE_MODE'];context={};traces=[];scores=[];evidences=[];controls=[]
cfg=json.loads(Path('/workspace/configs/independent-cases-2026-11-11.json').read_text());require_protocol(cfg)
def write(n,x):
    with (OUT/n).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def arr(t):return t.detach().float().cpu().numpy()
def save(n,**x):np.savez_compressed(OUT/n,**x);return {'file':n,'sha256':sha256_file(OUT/n)}
try:
    assert sha256_file(Path('/opt/cosmos-policy/cosmos_policy/experiments/robot/cosmos_utils.py'))==cfg['installed_cosmos_utils_sha256']
    adapter=CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16');model=adapter.model;c=adapter.cfg
    from cosmos_policy.experiments.robot.cosmos_utils import get_action,get_future_state_prediction,get_value_prediction,get_future_images_from_generated_samples,rescale_proprio
    from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
    assert model.config.state_t==11 and model.config.min_num_conditional_frames==5 and c.mask_current_state_action_for_value_prediction is False
    original_generate=model.generate_samples_from_batch;original_encode=model.encode
    def traced(batch,**kwargs):
        n=len(traces)+1;assert n<=(1 if mode=='setup' else 26)
        previous=kwargs.get('previous_generated_latent');before=previous.clone() if previous is not None else None
        write(f'request{n:03d}.json',{**context,'call':n,'steps':kwargs['num_steps'],'seed':kwargs['seed'],'conditioning':int(batch['num_conditional_frames'])})
        t=time.monotonic();result=original_generate(batch,**kwargs);torch.cuda.synchronize();sample=result[0] if isinstance(result,tuple) else result
        data={'output':arr(sample)}
        row={**context,'call':n,'steps':kwargs['num_steps'],'seed':kwargs['seed'],'conditioning':int(batch['num_conditional_frames']),
             'finite':bool(torch.isfinite(sample).all()),'seconds':time.monotonic()-t,'peak_allocated_bytes':torch.cuda.max_memory_allocated()}
        if before is not None:
            data['input']=arr(before);row.update(previous_unchanged=torch.equal(before,previous),action_equal=torch.equal(before[:,:,5],sample[:,:,5]),
                future_equal=torch.equal(before[:,:,6:10],sample[:,:,6:10]))
        row.update(save(f'call{n:03d}.npz',**data));traces.append(row);write(f'trace{n:03d}.json',row)
        assert row['finite']
        if before is not None:
            assert row['previous_unchanged'] and row['action_equal']
            assert row['conditioning']==(6 if context['kind']=='future' else 10)
            if context['kind']=='value':assert row['future_equal']
        return result
    model.generate_samples_from_batch=traced
    pack=json.loads(Path('/inputs/pack.json').read_text())
    allowed={'id','origin','plan_steps','observation','candidate','input_digest','candidate_digest','actual'}
    assert set(pack)=={'schema','cases'} and pack['schema']=='wmd.independent-evidence-input.v1'
    assert all(set(x)==allowed for x in pack['cases'])
    origin=210 if mode=='setup' else int(mode[1:]);cases=[x for x in pack['cases'] if x['origin']==origin]
    assert len(cases)==(1 if mode=='setup' else 2)
    regenerated={}
    for case in sorted(cases,key=lambda x:x['plan_steps']):
        obs,m=read_bundle(Path('/inputs/observations')/case['observation']);assert m['digest']==case['input_digest']
        candidate,cm=read_candidate(Path('/inputs/candidates')/case['candidate'],m['digest']);assert cm['digest']==case['candidate_digest']
        context={'kind':'base','origin':origin,'plan_steps':case['plan_steps'],'id':case['id']};captures=[]
        def capture(state):
            result=original_encode(state);captures.append((state.clone(),result.contiguous().float().clone()));return result
        model.encode=capture
        with torch.inference_mode():
            r=get_action(c,model,adapter.stats,prepare_observation(obs,flip_images=c.flip_images),m['instruction'],seed=195,
                randomize_seed=False,num_denoising_steps_action=case['plan_steps'],generate_future_state_and_value_in_parallel=True)
        model.encode=original_encode
        assert len(captures)==1 and np.array_equal(np.asarray(r['actions']),candidate['actions']) and r['value_prediction']==cm['value']
        assert all(np.array_equal(r['future_image_predictions'][k],candidate[k]) for k in r['future_image_predictions'])
        video,encoded=captures[0]
        with torch.inference_mode():repeat_encoded=original_encode(video).contiguous().float()
        assert torch.equal(encoded,repeat_encoded),'Identical VAE encoding not exact'
        r['source_video']=video;r['clean_encoded']=encoded;regenerated[case['plan_steps']]=r
        controls.append({**context,'exact_actions_images_value':True,'codec_repeat_exact':True,
                         **save(f"source-p{case['plan_steps']}.npz",video=arr(video),clean_encoded=arr(encoded),base=arr(r['generated_latent']))})
    write('runtime.json',{'runtime_profile':adapter.runtime_profile,'stats':{k:np.asarray(adapter.stats[k]).tolist() for k in ('proprio_min','proprio_max')},'load_and_controls_seconds':time.monotonic()-start})
    def decode(latent,r):
        i=r['latent_indices']
        with torch.inference_mode():
            result=get_future_images_from_generated_samples(model,latent.clone(),c,r['orig_clean_latent_frames'],[0,1,5,6],
                 i['future_wrist_image_latent_idx'],i['future_wrist_image2_latent_idx'],i['future_image_latent_idx'],i['future_image2_latent_idx'],temporal_compression_factor=4)
        return {k:v[0] for k,v in result.items() if v is not None}
    if mode=='setup':
        r=regenerated[5];prop=repeated_vector_mean(arr(r['generated_latent'][0,:,6]))
        with torch.inference_mode():composite,encoded,quantized=encode_evidence(model,r['source_video'],r['clean_encoded'],r['generated_latent'],r['future_image_predictions'],prop)
        error=float(np.max(abs(repeated_vector_mean(arr(composite[0,:,6]))-arr(quantized)[0])))
        assert error<=1e-6
        images=decode(composite,r);assert all(x.shape==(224,224,3) and x.dtype==np.uint8 for x in images.values())
        write('completed.json',{'status':'completed','generation_calls':1,'codec_repeat_exact':True,'changed_future_preserves_encoded_past':True,
             'constructed_prefix_exact':True,'injected_proprio_roundtrip_error':error,'controls':controls,'semantic_value_calls':0,'seconds':time.monotonic()-start})
    else:
        assert torch.equal(regenerated[5]['generated_latent'][:,:,:5],regenerated[20]['generated_latent'][:,:,:5])
        for case in sorted(cases,key=lambda x:x['plan_steps']):
            r=regenerated[case['plan_steps']];assert case['actual'] is not None
            assert set(case['actual'])=={'manifest_digest','canonical_sha256'}
            base_reference=r['generated_latent'].clone();clean_reference=r['orig_clean_latent_frames'].clone()
            actual,am=read_bundle(Path('/inputs/actuals')/case['id']);assert am['digest']==case['actual']['manifest_digest']
            canonical=Path('/inputs/canonical')/(case['id']+'.npz');assert sha256_file(canonical)==case['actual']['canonical_sha256']
            with np.load(canonical,allow_pickle=False) as z:images={'future_wrist_image':z['robot0_eye_in_hand_image'],'future_image':z['robot0_agentview_left_image'],'future_image2':z['robot0_agentview_right_image']}
            true=np.concatenate([actual[k] for k in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')]);norm=rescale_proprio(true,adapter.stats)
            with torch.inference_mode():oracle,oracle_encoded,quantized=encode_evidence(model,r['source_video'],r['clean_encoded'],r['generated_latent'],images,norm)
            oracle_file=save(case['id']+'-oracle.npz',latent=arr(oracle),encoded=arr(oracle_encoded),normalized_proprio=repeated_vector_mean(arr(oracle[0,:,6])),**decode(oracle,r))
            for repeat,seed in enumerate(cfg['future_seeds']):
                context={'kind':'future','origin':origin,'plan_steps':case['plan_steps'],'id':case['id'],'repeat':repeat}
                indices={k:v for k,v in r['latent_indices'].items() if k.startswith('future_')}
                with torch.inference_mode():fr=get_future_state_prediction(c,model,clone(r['data_batch']),r['generated_latent'],r['orig_clean_latent_frames'],**indices,seed=seed,randomize_seed=False,num_denoising_steps_future_state=1)
                native=fr['future_state_samples_list'][0];prop=repeated_vector_mean(arr(native[0,:,6]))
                native_file=save(f"{case['id']}-native-r{repeat}.npz",latent=arr(native),normalized_proprio=prop,**fr['future_image_predictions'])
                with torch.inference_mode():bridge,bridge_encoded,quantized=encode_evidence(model,r['source_video'],r['clean_encoded'],r['generated_latent'],fr['future_image_predictions'],prop)
                bridge_file=save(f"{case['id']}-bridge-r{repeat}.npz",latent=arr(bridge),encoded=arr(bridge_encoded),normalized_proprio=repeated_vector_mean(arr(bridge[0,:,6])),**decode(bridge,r))
                for evidence,latent,file in zip(EVIDENCE,(native,bridge,oracle),(native_file,bridge_file,oracle_file)):
                    context={**context,'kind':'value','evidence':evidence}
                    with torch.inference_mode():v=get_value_prediction(c,model,clone(r['data_batch']),[latent],seed=cfg['value_seeds'][repeat],randomize_seed=False,num_denoising_steps_value=20)
                    row={**context,'value':v['value_prediction'],'future_seed':seed,'value_seed':cfg['value_seeds'][repeat],'evidence_file':file,'trace_file':traces[-1]['file']}
                    scores.append(row)
                evidences.extend([{'id':case['id'],'origin':origin,'plan_steps':case['plan_steps'],'repeat':repeat,'evidence':e,'artifact':f} for e,f in zip(EVIDENCE,(native_file,bridge_file,oracle_file))])
                assert torch.equal(r['generated_latent'],base_reference) and torch.equal(r['orig_clean_latent_frames'],clean_reference)
                assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=cfg['raw_evaluation_bytes_maximum']//4
        assert len(traces)==26 and len(scores)==18
        write('completed.json',{'status':'completed','origin':origin,'generation_calls':26,'scores':scores,'evidences':evidences,'controls':controls,'seconds':time.monotonic()-start})
except BaseException as exc:
    write('failure.json',{'error':repr(exc),'traceback':traceback.format_exc(),'context':context,'completed_generation_calls':len(traces),'scores':scores,'seconds':time.monotonic()-start});raise
