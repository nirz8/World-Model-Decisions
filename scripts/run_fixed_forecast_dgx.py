"""Single frozen stage; isolated inputs, fresh GPU lock/idle guard, hard timeout."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True)
p.add_argument('--stage',choices=['e210-02','e211','e212','e213'],required=True);a=p.parse_args()
root=Path('/raid/users_data/nsassy/World-Model-Decisions');assert os.getuid()==1005
source=a.source.resolve(strict=True);assert source.is_relative_to(root)
sys.path.insert(0,str(source/'src'))
from wmd.assets import sha256_file
from wmd.fixed_forecast import require_protocol,validate_public
from wmd.jobs import launch
config=source/'configs/fixed-action-forecast-2026-11-11.json';cfg=json.loads(config.read_text());require_protocol(cfg)
base=root/'outputs/fixed_action_forecast_2026-11-11';freeze=json.loads((base/'freeze02.json').read_text())
assert freeze['config_sha256']==sha256_file(config)
for name,digest in freeze['source_sha256'].items():assert sha256_file(source/name)==digest,name
gpu=a.stage!='preprocess'
incoming=base/('input' if gpu else 'actual-preprocess-input')
assert {x.name for x in incoming.iterdir()}==({'pack.json','observations','candidates'} if gpu else {'spec.json','observations'})
for name,digest in freeze['input_sha256' if gpu else 'actual_preprocess_sha256'].items():assert sha256_file(incoming/name)==digest
if gpu:
    validate_public(json.loads((incoming/'pack.json').read_text()))
    previous='preprocess' if a.stage=='e210-02' else ('e210-02' if a.stage=='e211' else 'e'+str(int(a.stage[1:])-1))
    assert json.loads((root/f'outputs/jobs/fixedforecast-20261111-{previous}/result.json').read_text())['state']=='succeeded'
    if previous!='preprocess':assert json.loads((base/previous/'completed.json').read_text())['structural_gate_passed'] is True
out=base/a.stage;out.mkdir();work=root/'tmp'/('fixedforecast-20261111-'+a.stage);work.mkdir()
image=root/'containers/sif/pytorch-2.7.0-cu126.sif';identity=json.loads(image.with_suffix('.json').read_text())
assert sha256_file(image)==identity['sif_sha256']
env=root/'containers/python/cosmos-torch270-v4';upstream=root/'containers/source/cosmos-policy-reference-v3'
assert sha256_file(upstream/'cosmos_policy/experiments/robot/cosmos_utils.py')==cfg['installed_cosmos_utils_sha256']
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd',
     '--pwd','/workspace','--workdir',str(work),'--net','--network','none']
binds=[(source/'src','/workspace/src'),(source/'diagnostics','/workspace/diagnostics'),(source/'configs','/workspace/configs'),
       (env,'/opt/wmd-python'),(incoming,'/inputs'),(upstream,'/opt/cosmos-policy' if gpu else '/source')]
if gpu:binds += [(root/'models','/models'),(root/'external/robocasa-cosmos-policy','/opt/robocasa'),(root/'external/robosuite','/opt/robosuite')]
for orig,dest in binds:
    assert orig.is_dir();cmd+=['--bind',f'{orig}:{dest}:ro']
cmd+=['--bind',f'{out}:/out:rw']
envs=['PYTHONPATH=/workspace/src:/opt/cosmos-policy:/opt/robocasa:/opt/robosuite','PYTHONDONTWRITEBYTECODE=1',
      'OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2','HF_HUB_DISABLE_IMPLICIT_TOKEN=1',
      'HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','TOKENIZERS_PARALLELISM=false','HF_HOME=/out/hf',
      'PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels','MPLCONFIGDIR=/tmp/mpl','WMD_REFERENCE_DTYPE=bfloat16']
lock=None;before=None
if gpu:
    index=cfg['gpu'];lock=(root/'tmp'/f'gpu-{index}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    row=subprocess.check_output(['nvidia-smi','-i',str(index),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
    uuid,used,util=[x.strip() for x in row.split(',')]
    excluded=json.loads((root/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    assert uuid not in excluded and int(used)<=512 and int(util)==0 and uuid not in apps
    before=row;cmd+=['--nv'];envs += [f'CUDA_VISIBLE_DEVICES={index}',f'WMD_ORIGIN={a.stage[1:].split("-")[0]}']
else:envs+=['CUDA_VISIBLE_DEVICES=']
envfile=out/'container.env';envfile.write_text('\n'.join(envs)+'\n');cmd+=['--env-file',str(envfile)]
worker='/workspace/diagnostics/'+('fixed_action_forecast_2026-11-11/worker.py' if gpu else 'judge_qualification_2026-11-10/preprocess.py')
cmd += [str(image),'/opt/wmd-python/bin/python',worker]
(out/'provenance.json').write_text(json.dumps({'stage':a.stage,'freeze':freeze,'gpu_before':before,'source':str(source),
     'sif_sha256':identity['sif_sha256'],'runtime_sha256':sha256_file(env/'provenance.json')},indent=2)+'\n')
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2]);os.environ['SINGULARITY_CACHEDIR']=str(root/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(root/'tmp')
timeout=cfg['origin_timeout_seconds']
if a.stage=='e210-02':
    prior=json.loads((root/'outputs/jobs/fixedforecast-20261111-e210/result.json').read_text())
    assert prior['state']=='failed' and json.loads((base/'e210/failure.json').read_text())['generation_calls_completed']==2
    assert not list((base/'e210').glob('*-f*-r*.npz'))
    timeout-=int(prior['elapsed_seconds'])+1
job,result=launch(root/'outputs/jobs','fixedforecast-20261111-'+a.stage,cmd,timeout,root,source/'scripts/run_job.py')
if gpu:(out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','-i',str(cfg['gpu']),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True))
print(json.dumps({'job':str(job),'result':result}));sys.exit(0 if result['state']=='succeeded' else 1)
