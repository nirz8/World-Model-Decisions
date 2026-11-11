"""Public current-state/action bank, separate actual targets and private outcomes."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.fixed_forecast import ORIGINS,PLANS,validate_public
from wmd.observation_bundle import read_bundle
from wmd.candidate_bundle import read_candidate

source=ROOT/'outputs/coffee_sampling_followup_2026-11-11/sampling-01/mirror/sampling-01'
base=ROOT/'outputs/fixed_action_forecast_2026-11-11'
incoming=base/'input';incoming.mkdir();(incoming/'observations').mkdir();(incoming/'candidates').mkdir()
actual=base/'actual-preprocess-input';actual.mkdir();(actual/'observations').mkdir()
frozen=json.loads((source/'frozen-plans-and-selectors.json').read_text());r=json.loads((source/'result.json').read_text())
old=json.loads((source/'cached-baseline.json').read_text())['branches'];assert r['status']=='completed'
cases=[];keys=[];spec={'observations':{}}
for origin in ORIGINS:
    info=frozen['origins'][str(origin)];observation=info['anchor_observation'];obs,m=read_bundle(source/'observations'/observation)
    assert m['provenance']['boundary']=='after96';shutil.copytree(source/'observations'/observation,incoming/'observations'/observation)
    for plan in PLANS:
        proposal=info['plans'][str(plan)];name=proposal['candidate'];data,manifest=read_candidate(source/'candidates'/name,m['digest'])
        assert manifest==proposal['manifest'] and manifest['runtime_profile'].get('joint_denoising_steps',5)==plan
        shutil.copytree(source/'candidates'/name,incoming/'candidates'/name)
        cid=hashlib.sha256(f'fixed-action-forecast-v1:{origin}:{plan}'.encode()).hexdigest()[:24]
        cases.append({'id':cid,'origin':origin,'plan_steps':plan,'observation':observation,'candidate':name,
                      'input_digest':m['digest'],'candidate_digest':manifest['digest']})
        rows=[x for x in (old if plan==5 else r['branches']) if x['origin']==origin]
        assert len(rows)==3 and all(x['completed'] and x['valid_start'] and type(x['success']) is bool for x in rows)
        successes=[int(next(x for x in rows if x['continuation_seed']==seed)['success']) for seed in (195,196,197)]
        target_name=info['baseline128_observation'] if plan==5 else next(x for x in rows if x['repeat']==0)['nominal32_receipt']['observation']
        target_path=source/'observations'/target_name;target,tm=read_bundle(target_path)
        assert tm['provenance']['boundary']=='after128'
        raw=target_path/'observation.npz';digest=sha256_file(raw);dest=actual/'observations'/digest;dest.mkdir(exist_ok=True)
        shutil.copy2(raw,dest/'observation.npz');spec['observations'][digest]=digest
        keys.append({'id':cid,'origin':origin,'plan_steps':plan,'successes':successes,'actual_repeat':0,
                     'target_raw_sha256':digest,'target_manifest_digest':tm['digest'],
                     'true_proprio':np.concatenate([target[k] for k in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')]).tolist()})
def write(path,obj):
    with path.open('x') as f:json.dump(obj,f,indent=2);f.write('\n')
write(incoming/'pack.json',validate_public({'schema':'wmd.fixed-action-input.v1','cases':cases}))
write(actual/'spec.json',spec);write(base/'private-key.json',keys)
write(base/'source-bank.json',{'sampling_result_sha256':sha256_file(source/'result.json'),
    'cached_baseline_sha256':sha256_file(source/'cached-baseline.json'),'original_frozen_plans_sha256':sha256_file(source/'frozen-plans-and-selectors.json'),
    'task_rollouts_reused':24,'new_task_rollouts':0})
print(json.dumps({'cases':len(cases),'actual_targets':len(spec['observations']),'pack_sha256':sha256_file(incoming/'pack.json')}))
