"""Only rescore saved futures. No new prediction, action or simulator call."""
import json, os, time, traceback
from pathlib import Path
import numpy as np
import torch
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.assets import sha256_file
from wmd.candidate_bundle import read_candidate, CAMERAS
from wmd.observation_bundle import read_bundle
from wmd.endpoint_oracle import clone
from wmd.fixed_forecast import validate_public
from wmd.future_sensitivity import CONDITIONS, intervene

OUT=Path('/out');INPUT=Path('/inputs');origin=int(os.environ['WMD_ORIGIN']);started=time.monotonic()
cfg=json.loads(Path('/workspace/configs/future-sensitivity-2026-11-16.json').read_text())
assert origin in cfg['origins'] and cfg['maximum_generation_calls']==98
pack=validate_public(json.loads((INPUT/'pack.json').read_text()))
inventory=json.loads((INPUT/'score-inputs.json').read_text())
context={};traces=[];scores=[];admissions=[]
def write(n,x):
    with (OUT/n).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def arr(t):return t.detach().float().cpu().numpy()
def save(n,**x):
    np.savez_compressed(OUT/n,**x)
    return {'file':n,'sha256':sha256_file(OUT/n)}
try:
    assert sha256_file('/opt/cosmos-policy/cosmos_policy/experiments/robot/cosmos_utils.py')==cfg['installed_cosmos_utils_sha256']
    adapter=CosmosCandidateModel(execution_profile='torch-reference',precision='bfloat16');model=adapter.model;c=adapter.cfg
    from cosmos_policy.experiments.robot.cosmos_utils import get_action,get_value_prediction,extract_action_chunk_from_latent_sequence,unnormalize_actions
    from cosmos_policy.experiments.robot.robocasa.run_robocasa_eval import prepare_observation
    assert model.config.min_num_conditional_frames==5 and model.config.state_t==11 and not c.mask_current_state_action_for_value_prediction
    write('runtime.json',{'runtime_profile':adapter.runtime_profile,'load_seconds':time.monotonic()-started})
    generate=model.generate_samples_from_batch
    def traced(batch,**kwargs):
        n=len(traces)+1;assert n<=(25 if origin in (210,211) else 24)
        previous=kwargs['previous_generated_latent'];before=previous.clone()
        assert int(batch['num_conditional_frames'])==10 and kwargs['num_steps']==20
        write(f'request{n:03d}.json',{**context,'call':n,'steps':kwargs['num_steps'],'seed':kwargs['seed']})
        t=time.monotonic();result=generate(batch,**kwargs);torch.cuda.synchronize()
        assert isinstance(result,torch.Tensor)
        row={**context,'call':n,'steps':int(kwargs['num_steps']),'seed':int(kwargs['seed']),
            'conditioning':int(batch['num_conditional_frames']),'seconds':time.monotonic()-t,
            'finite':bool(torch.isfinite(result).all()),'previous_unchanged':torch.equal(before,previous),
            'conditioned_frames_equal':torch.equal(before[:,:,:10],result[:,:,:10]),
            **save(f'call{n:03d}.npz',input=arr(before),output=arr(result))}
        traces.append(row);write(f'trace{n:03d}.json',row)
        assert row['finite'] and row['previous_unchanged'] and row['conditioned_frames_equal']
        return result
    sources={};cached={};expected={}
    for case in sorted((x for x in pack['cases'] if x['origin']==origin),key=lambda x:x['plan_steps']):
        cid=case['id'];plan=case['plan_steps']
        obs,m=read_bundle(INPUT/'observations'/case['observation']);assert m['digest']==case['input_digest']
        candidate,cm=read_candidate(INPUT/'candidates'/case['candidate'],m['digest']);assert cm['digest']==case['candidate_digest']
        with np.load(INPUT/'latents'/(cid+'.npz'),allow_pickle=False) as z:base=torch.from_numpy(z['base']).cuda()
        replay_count=[]
        def replay(batch,**kwargs):
            assert not replay_count and kwargs['return_orig_clean_latent_frames'] and int(batch['num_conditional_frames'])==5
            model._normalize_video_databatch_inplace(batch);model._augment_image_dim_inplace(batch)
            _,clean=model.get_x0_fn_from_batch(batch,1.5,is_negative_prompt=False,skip_vae_encoding=False,return_orig_clean_latent_frames=True)
            replay_count.append(True);return base.clone(),clean
        model.generate_samples_from_batch=replay
        with torch.inference_mode():
            r=get_action(c,model,adapter.stats,prepare_observation(obs,flip_images=c.flip_images),m['instruction'],seed=195,
                randomize_seed=False,num_denoising_steps_action=plan,generate_future_state_and_value_in_parallel=True)
        assert len(replay_count)==1 and torch.equal(r['generated_latent'],base)
        assert np.array_equal(np.asarray(r['actions']),candidate['actions']) and r['value_prediction']==cm['value']
        assert all(np.array_equal(r['future_image_predictions'][k],candidate[k]) for k in CAMERAS)
        sources[plan]=(case,r)
        for repeat in range(3):
            entry=next(x for x in inventory if (x['origin'],x['plan'],x['repeat'])==(origin,plan,repeat))
            path=INPUT/'scores'/entry['file'];assert sha256_file(path)==entry['sha256']
            with np.load(path,allow_pickle=False) as z:cached[plan,repeat]=z['input'];expected[plan,repeat]=z['output']
            latent=torch.from_numpy(cached[plan,repeat]).cuda()
            assert torch.equal(latent[:,:,:5],base[:,:,:5])
            with torch.inference_mode():normalized=extract_action_chunk_from_latent_sequence(latent,(32,7),torch.tensor([5],device='cuda')).float().cpu().numpy()
            assert np.array_equal(unnormalize_actions(normalized,adapter.stats)[0],candidate['actions'])
            admissions.append({'id':cid,'plan':plan,'repeat':repeat,'context_replay_exact':True,'commands_bit_equal':True,
                'input_file':entry['file'],'saved_value':entry['value']})
    assert len(sources)==2 and len(admissions)==6
    assert torch.equal(sources[5][1]['generated_latent'][:,:,:5],sources[20][1]['generated_latent'][:,:,:5])
    write('admissions.json',admissions)
    model.generate_samples_from_batch=traced
    def score(plan,repeat,condition,duplicate=False):
        global context
        case,r=sources[plan];donor=25-plan
        composite=intervene(cached[plan,repeat],cached[donor,repeat],condition)
        context={'origin':origin,'plan':plan,'repeat':repeat,'condition':condition,'duplicate':duplicate,
            'future_donor_plan':plan if condition=='own' else donor}
        with torch.inference_mode():
            vr=get_value_prediction(c,model,clone(r['data_batch']),[torch.from_numpy(composite).cuda()],
                seed=cfg['value_seeds'][repeat],randomize_seed=False,num_denoising_steps_value=20)
        value=float(vr['value_prediction']);row={**context,'value':value,'value_seed':cfg['value_seeds'][repeat],'trace_file':traces[-1]['file']}
        if condition=='own':
            entry=next(x for x in inventory if (x['origin'],x['plan'],x['repeat'])==(origin,plan,repeat))
            with np.load(OUT/traces[-1]['file'],allow_pickle=False) as z:exact=np.array_equal(z['output'],expected[plan,repeat])
            row['archive_output_exact']=exact;row['archive_value_exact']=value==entry['value']
            assert exact and row['archive_value_exact'],'Archived scoring replay differs'
        scores.append(row);write(f'score{len(scores):03d}.json',row)
        assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=cfg['maximum_output_bytes']//4
    # Admit an exact same-input scoring replay before mismatched evidence.
    for plan in (5,20):
        for repeat in range(3):
            score(plan,repeat,'own')
            if plan==5 and repeat==0 and origin in (210,211):score(plan,repeat,'own',True)
    for plan in (5,20):
        for repeat in range(3):
            for condition in CONDITIONS[1:]:score(plan,repeat,condition)
    assert len(traces)==(25 if origin in (210,211) else 24)
    write('completed.json',{'status':'completed','origin':origin,'generation_calls':len(traces),'scores':scores,
        'admissions':admissions,'seconds':time.monotonic()-started,'new_simulator_trials':0,'new_forecasts':0})
except BaseException as exc:
    write('failure.json',{'error':repr(exc),'traceback':traceback.format_exc(),'context':context,
        'generation_calls':len(traces),'scores':scores,'seconds':time.monotonic()-started});raise
