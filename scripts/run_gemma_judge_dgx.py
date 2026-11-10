"""Bounded isolated Gemma setup/inference; private grading files are never mounted."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--source',type=Path,required=True)
p.add_argument('--stage',choices=['runtime','metadata','preprocess','cpu','cpu02','download','audit','compatibility','qualification','generated'],required=True)
p.add_argument('--bf16-repair',action='store_true')
a=p.parse_args()
root=Path('/raid/users_data/nsassy/World-Model-Decisions');assert os.getuid()==1005
source=a.source.resolve(strict=True);assert source.is_relative_to(root)
sys.path.insert(0,str(source/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch
config_path=source/'configs/gemma-judge-2026-11-10.json';config=json.loads(config_path.read_text())
base=root/'outputs/gemma_judge_2026-11-10';base.mkdir(exist_ok=True)
gpu_stage=a.stage in config['requests']
profile='bf16-repair' if a.bf16_repair else 'fp16'
suffix=a.stage+('-bf16' if a.bf16_repair else '')
if a.bf16_repair:
    assert a.stage in ('compatibility','qualification')
    failed=root/'outputs/jobs/gemmajudge-20261110-compatibility'
    assert json.loads((failed/'result.json').read_text())['state']=='failed'
    assert 'Nonfinite FP16 prefill logits' in (failed/'stderr.log').read_text()
    assert not (base/'compatibility/completed.json').exists()
    repair_path=source/'configs/gemma-bf16-repair-2026-11-10.json'
    repair=json.loads(repair_path.read_text());assert repair['max_total_requests_including_failed_fp16']<=config['max_model_requests']
def passed(stage):
    assert json.loads((root/'outputs/jobs'/('gemmajudge-20261110-'+stage)/'result.json').read_text())['state']=='succeeded'
if a.stage in ('cpu','cpu02','download','audit') or gpu_stage:
    passed('runtime');passed('metadata')
if a.stage=='cpu02':
    inspected=json.loads((base/'cpu-inspect04/inspection.json').read_text())
    assert inspected['parameters']==31273086512 and inspected['checkpoint_state_elements']==31273088876
    assert not inspected['missing_from_model'] and inspected['extra_in_model']==['lm_head.weight']
if a.stage in ('download','audit'):
    first=json.loads((root/'outputs/jobs/gemmajudge-20261110-cpu/result.json').read_text())
    passed('cpu' if first['state']=='succeeded' else 'cpu02')
if gpu_stage:
    passed('download');passed('audit')
    suite=json.loads((base/'suite.json').read_text())
    assert suite['protocol_sha256']==sha256_file(config_path)
    if a.stage!='compatibility':
        gate=json.loads((base/('compatibility-bf16-gate.json' if a.bf16_repair else 'compatibility-gate.json')).read_text())
        assert gate['passed'] and gate['protocol_sha256']==suite['protocol_sha256']
        if a.bf16_repair:assert gate['repair_sha256']==sha256_file(repair_path)
    if a.stage=='generated':
        gate=json.loads((base/'qualification-grade.json').read_text())
        assert gate['passed'] and gate['protocol_sha256']==suite['protocol_sha256']
out=base/suffix;out.mkdir()
work=root/'tmp'/('gemmajudge-20261110-'+suffix);work.mkdir()
overlay=root/'containers/python/gemma55-overlay-v1'
model=root/'models/judge-gemma4-31b-842da37'
if a.stage=='runtime':overlay.mkdir()
else:
    if a.stage not in ('metadata','preprocess'):assert (overlay/'provenance.json').is_file()
if a.stage=='metadata':model.mkdir()
image=root/'containers/sif/pytorch-2.7.0-cu126.sif'
identity=json.loads(image.with_suffix('.json').read_text());assert sha256_file(image)==identity['sif_sha256']
env=root/'containers/python/cosmos-torch270-v4'
online=a.stage in ('runtime','metadata','download')
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd',
     '--pwd','/workspace','--workdir',str(work)]
if not online:cmd+=['--net','--network','none']
for orig,dest in [(source/'src','/workspace/src'),(source/'diagnostics','/workspace/diagnostics'),
                  (source/'configs','/workspace/configs'),(env,'/opt/wmd-python')]:
    cmd+=['--bind',f'{orig}:{dest}:ro']
cmd+=['--bind',f'{out}:/out:rw']
envs=['PYTHONDONTWRITEBYTECODE=1','OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2',
      'HF_HUB_DISABLE_IMPLICIT_TOKEN=1','TOKENIZERS_PARALLELISM=false','HF_HOME=/out/hf',
      'WMD_GEMMA_MODE='+('cpu' if a.stage=='cpu02' else a.stage),'PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels']
envs+=['WMD_GEMMA_PROFILE='+profile]
if not online:envs+=['HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1']
if a.stage in ('runtime','metadata','download','preprocess'):
    envs+=['PYTHONPATH=/workspace/src']
else:
    envs+=['PYTHONPATH=/opt/wmd-gemma:/workspace/src']
if a.stage=='runtime':
    cmd+=['--bind',f'{overlay}:/overlay:rw','--bind',f'{root}/tmp/wmd-gemma4-wheels-20261110:/wheel:ro']
elif a.stage not in ('metadata','download','preprocess'):
    cmd+=['--bind',f'{overlay}:/opt/wmd-gemma:ro']
if a.stage not in ('runtime','preprocess'):
    cmd+=['--bind',f'{model}:/model:'+('rw' if a.stage in ('metadata','download') else 'ro')]
incoming=None
if a.stage=='preprocess':
    incoming=base/'preprocess-input'
    cmd+=['--bind',f'{root}/containers/source/cosmos-policy-reference-v3:/source:ro']
elif a.stage=='audit' or gpu_stage:
    incoming=base/(('audit' if a.stage=='audit' else a.stage)+'-input')
if incoming:
    assert incoming.is_dir()
    if a.stage!='preprocess':
        assert {f.name for f in incoming.iterdir()}=={'pack.json','images'}
        from wmd.gemma_judge import validate_public
        pack=validate_public(json.loads((incoming/'pack.json').read_text()))
        if gpu_stage:
            assert sha256_file(incoming/'pack.json')==suite['stages'][a.stage]['pack_sha256']
            assert len(pack['cases'])==config['requests'][a.stage]
    cmd+=['--bind',f'{incoming}:/inputs:ro']
locks=[];before={}
if gpu_stage:
    excluded=json.loads((root/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
    for gpu in config['gpus']:
        lock=(root/'tmp'/f'gpu-{gpu}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(lock)
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    for gpu in config['gpus']:
        row=subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
        uuid,used,util=[x.strip() for x in row.split(',')]
        assert uuid not in excluded and int(used)<=512 and int(util)==0 and uuid not in apps
        before[str(gpu)]=row
    cmd+=['--nv'];envs+=['CUDA_VISIBLE_DEVICES='+','.join(str(x) for x in config['gpus'])]
else:envs+=['CUDA_VISIBLE_DEVICES=']
# Env-file preserves the comma-separated CUDA device list as one value.
env_file=out/'container.env';env_file.write_text('\n'.join(envs)+'\n')
cmd+=['--env-file',str(env_file)]
diag='/workspace/diagnostics/gemma_judge_2026-11-10/'
worker={'runtime':diag+'setup_runtime.py','metadata':diag+'assets.py','download':diag+'assets.py',
        'preprocess':'/workspace/diagnostics/judge_qualification_2026-11-10/preprocess.py'}.get(a.stage,diag+'worker.py')
cmd+=[str(image),'/opt/wmd-python/bin/python',worker]
provenance={'stage':a.stage,'protocol_sha256':sha256_file(config_path),'sif_sha256':identity['sif_sha256'],
    'precision_profile':profile,'repair_sha256':sha256_file(repair_path) if a.bf16_repair else None,
    'base_runtime_provenance_sha256':sha256_file(env/'provenance.json'),'gpu_before':before,
    'input_sha256':sha256_file(incoming/('spec.json' if a.stage=='preprocess' else 'pack.json')) if incoming else None,
    'source_sha256':{str(f.relative_to(source)):sha256_file(f) for f in
        list((source/'diagnostics/gemma_judge_2026-11-10').glob('*.py'))+[Path(__file__),config_path]
        +([source/'src/wmd/gemma_judge.py'] if (source/'src/wmd/gemma_judge.py').exists() else [])}}
(out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
os.environ['SINGULARITY_CACHEDIR']=str(root/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(root/'tmp')
timeout=(config['gpu_timeouts'][a.stage] if gpu_stage else config['runtime']['setup_timeout_seconds']
         if a.stage=='runtime' else config['download_timeout_seconds'] if a.stage=='download' else config['cpu_timeout_seconds'])
job,result=launch(root/'outputs/jobs','gemmajudge-20261110-'+suffix,cmd,timeout,root,source/'scripts/run_job.py')
if gpu_stage:
    (out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True))
print(json.dumps({'job':str(job),'result':result}))
sys.exit(0 if result['state']=='succeeded' else 1)
