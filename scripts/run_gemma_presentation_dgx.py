"""Fresh idle guards and one isolated CPU/GPU presentation-diagnostic job."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True)
p.add_argument('--stage',choices=['infer-stills'],required=True);a=p.parse_args()
root=Path('/raid/users_data/nsassy/World-Model-Decisions');assert os.getuid()==1005
source=a.source.resolve(strict=True);assert source.is_relative_to(root)
sys.path.insert(0,str(source/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch
config=source/'configs/gemma-presentation-2026-11-10.json';cfg=json.loads(config.read_text())
base=root/'outputs/gemma_presentation_2026-11-10';freeze=json.loads((base/'freeze03.json').read_text())
assert freeze['config_sha256']==sha256_file(config)
for name,digest in freeze['source_sha256'].items():assert sha256_file(source/name)==digest,name
incoming=base/'input';assert {x.name for x in incoming.iterdir()}=={'pack.json','images'}
assert sha256_file(incoming/'pack.json')==freeze['pack_sha256']
gpu=True
prior=json.loads((root/'outputs/jobs/gemmapres-20261110-infer/result.json').read_text())
assert prior['state']=='failed' and 'torch.OutOfMemoryError' in (root/'outputs/jobs/gemmapres-20261110-infer/stderr.log').read_text()
assert not list((base/'infer').glob('*-numerics.json')) and not (base/'infer/completed.json').exists()
assert freeze['unaffected_stills_only'] and freeze['model_calls_including_failed_video_ceiling']==11
timeout=min(1730,int(cfg['gpu_timeout_seconds']-prior['elapsed_seconds'])-1);assert timeout>0
if gpu:
    assert json.loads((root/'outputs/jobs/gemmapres-20261110-audit02/result.json').read_text())['state']=='succeeded'
    assert json.loads((base/'audit02/completed.json').read_text())['audited_payloads']==15
out=base/a.stage;out.mkdir();work=root/'tmp'/('gemmapres-20261110-'+a.stage);work.mkdir()
image=root/'containers/sif/pytorch-2.7.0-cu126.sif'
identity=json.loads(image.with_suffix('.json').read_text());assert sha256_file(image)==identity['sif_sha256']
env=root/'containers/python/cosmos-torch270-v4';overlay=root/'containers/python/gemma55-overlay-v1'
model=root/'models/judge-gemma4-31b-842da37'
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd',
     '--pwd','/workspace','--workdir',str(work),'--net','--network','none']
for orig,dest in [(source/'src','/workspace/src'),(source/'diagnostics','/workspace/diagnostics'),
                  (source/'configs','/workspace/configs'),(env,'/opt/wmd-python'),(overlay,'/opt/wmd-gemma'),
                  (model,'/model'),(incoming,'/inputs')]:
    cmd+=['--bind',f'{orig}:{dest}:ro']
cmd+=['--bind',str(out)+':/out:rw']
if gpu:cmd+=['--bind',str(base/'audit02')+':/audit:ro']
envs=['PYTHONPATH=/opt/wmd-gemma:/workspace/src','PYTHONDONTWRITEBYTECODE=1','OMP_NUM_THREADS=2',
      'OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2','HF_HUB_DISABLE_IMPLICIT_TOKEN=1',
      'HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','TOKENIZERS_PARALLELISM=false',
      'HF_HOME=/out/hf','PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels','WMD_PRESENTATION_MODE='+a.stage]
locks=[];before={}
if gpu:
    excluded=json.loads((root/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
    for index in cfg['gpus']:
        lock=(root/'tmp'/f'gpu-{index}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(lock)
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    for index in cfg['gpus']:
        row=subprocess.check_output(['nvidia-smi','-i',str(index),'--query-gpu=uuid,memory.used,utilization.gpu',
                                     '--format=csv,noheader,nounits'],text=True).strip()
        uuid,used,util=[x.strip() for x in row.split(',')]
        assert uuid not in excluded and int(used)<=512 and int(util)==0 and uuid not in apps
        before[str(index)]=row
    cmd+=['--nv'];envs+=['CUDA_VISIBLE_DEVICES=1,2,3']
else:envs+=['CUDA_VISIBLE_DEVICES=']
envfile=out/'container.env';envfile.write_text('\n'.join(envs)+'\n');cmd+=['--env-file',str(envfile)]
cmd+=[str(image),'/opt/wmd-python/bin/python','/workspace/diagnostics/gemma_presentation_2026-11-10/worker.py']
(out/'provenance.json').write_text(json.dumps({'stage':a.stage,'freeze':freeze,'gpu_before':before,
    'sif_sha256':identity['sif_sha256'],'base_runtime_sha256':sha256_file(env/'provenance.json'),
    'overlay_sha256':sha256_file(overlay/'provenance.json'),'source':str(source)},indent=2)+'\n')
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
os.environ['SINGULARITY_CACHEDIR']=str(root/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(root/'tmp')
job,result=launch(root/'outputs/jobs','gemmapres-20261110-'+a.stage,cmd,
    timeout,root,source/'scripts/run_job.py')
if gpu:
    (out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu',
                                                          '--format=csv,noheader,nounits'],text=True))
print(json.dumps({'job':str(job),'result':result}));sys.exit(0 if result['state']=='succeeded' else 1)
