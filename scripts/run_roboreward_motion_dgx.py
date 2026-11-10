"""Execute one immutable, network-free saved-motion stage on the DGX."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--source',type=Path,required=True)
p.add_argument('--stage',choices=['preprocess','audit','controls','plans'],required=True)
p.add_argument('--gpu',type=int,choices=[1,2])
a=p.parse_args()
root=Path('/raid/users_data/nsassy/World-Model-Decisions')
assert os.getuid()==1005
source=a.source.resolve(strict=True);assert source.is_relative_to(root)
sys.path.insert(0,str(source/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch
from wmd.roboreward_motion import validate_public

config_path=source/'configs/roboreward-motion-2026-11-10.json'
config=json.loads(config_path.read_text())
base=root/'outputs/roboreward_motion_2026-11-10'
gpu_stage=a.stage in ('controls','plans')
assert gpu_stage==(a.gpu is not None)
if a.stage=='preprocess':
    incoming=base/'preprocess-input'
elif a.stage=='audit':
    incoming=base/'controls-input'
else:
    incoming=base/(a.stage+'-input')
    suite=json.loads((base/'suite.json').read_text())
    assert suite['protocol_sha256']==sha256_file(config_path)
    pack=validate_public(json.loads((incoming/'pack.json').read_text()))
    assert sha256_file(incoming/'pack.json')==suite['stages'][a.stage]['pack_sha256']
    assert len(pack['cases'])==config['calls_by_stage'][a.stage]
    assert json.loads((root/'outputs/jobs/robomotion-20261110-audit/result.json').read_text())['state']=='succeeded'
    if a.stage=='plans':
        gate=json.loads((base/'grade-controls.json').read_text())
        assert gate['controls_passed'] is True and gate['protocol_sha256']==suite['protocol_sha256']
        assert gate['pack_sha256']==suite['stages']['controls']['pack_sha256']
assert incoming.is_dir()
if a.stage!='preprocess':
    assert {f.name for f in incoming.iterdir()}=={'pack.json','images'}
out=base/a.stage;out.mkdir()
work=root/'tmp'/('robomotion-20261110-'+a.stage);work.mkdir()
image=root/'containers/sif/pytorch-2.7.0-cu126.sif'
identity=json.loads(image.with_suffix('.json').read_text())
assert sha256_file(image)==identity['sif_sha256']
env=root/'containers/python/cosmos-torch270-v4'
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd',
     '--pwd','/workspace','--workdir',str(work),'--net','--network','none']
for origin,target in [(source/'src','/workspace/src'),(source/'diagnostics','/workspace/diagnostics'),
                      (source/'configs','/workspace/configs'),(env,'/opt/wmd-python'),
                      (incoming,'/inputs')]:
    cmd+=['--bind',f'{origin}:{target}:ro']
cmd+=['--bind',f'{out}:/out:rw']
envs=['PYTHONPATH=/workspace/src','PYTHONDONTWRITEBYTECODE=1','OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2',
      'MKL_NUM_THREADS=2','TOKENIZERS_PARALLELISM=false','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1',
      'HF_HUB_DISABLE_IMPLICIT_TOKEN=1','HF_HOME=/out/hf','PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels',
      'WMD_MOTION_MODE='+('infer' if gpu_stage else 'audit')]
before=None
if gpu_stage:
    lock=(root/'tmp'/f'gpu-{a.gpu}.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    before=subprocess.check_output(['nvidia-smi','-i',str(a.gpu),'--query-gpu=uuid,memory.used,utilization.gpu',
                                    '--format=csv,noheader,nounits'],text=True).strip()
    uuid,used,util=[x.strip() for x in before.split(',')]
    excluded=json.loads((root/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    assert uuid not in excluded and int(used)<=512 and int(util)==0 and uuid not in apps
    cmd+=['--nv'];envs += [f'CUDA_VISIBLE_DEVICES={a.gpu}']
else:
    envs+=['CUDA_VISIBLE_DEVICES=']
if a.stage=='preprocess':
    cmd+=['--bind',f'{root}/containers/source/cosmos-policy-reference-v3:/source:ro']
    worker='/workspace/diagnostics/judge_qualification_2026-11-10/preprocess.py'
else:
    cmd+=['--bind',f'{root}/models/judge-roboreward-8b-3a185b4:/model:ro']
    worker='/workspace/diagnostics/roboreward_motion_2026-11-10/worker.py'
cmd+=['--env',','.join(envs),str(image),'/opt/wmd-python/bin/python',worker]
provenance={'stage':a.stage,'protocol_sha256':sha256_file(config_path),'sif_sha256':identity['sif_sha256'],
    'runtime_provenance_sha256':sha256_file(env/'provenance.json'),'gpu_before':before,
    'input_sha256':sha256_file(incoming/('spec.json' if a.stage=='preprocess' else 'pack.json')),
    'source_sha256':{str(f.relative_to(source)):sha256_file(f) for f in
        [source/'src/wmd/roboreward.py',source/'src/wmd/roboreward_motion.py',Path(__file__),
         source/'diagnostics/roboreward_motion_2026-11-10/worker.py',
         source/'diagnostics/judge_qualification_2026-11-10/preprocess.py']}}
(out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
os.environ['SINGULARITY_CACHEDIR']=str(root/'cache/singularity')
os.environ['SINGULARITY_TMPDIR']=str(root/'tmp')
job,result=launch(root/'outputs/jobs','robomotion-20261110-'+a.stage,cmd,
                  config['gpu_timeout_per_stage'] if gpu_stage else config['cpu_timeout_per_stage'],
                  root,source/'scripts/run_job.py')
if gpu_stage:
    (out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','-i',str(a.gpu),
        '--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True))
print(json.dumps({'job':str(job),'result':result}))
sys.exit(0 if result['state']=='succeeded' else 1)
