"""Bounded offline scorer jobs. No simulator capability, collection or retries."""
import argparse, fcntl, json, os, subprocess, sys, time
from pathlib import Path
ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions')
SOURCE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(SOURCE/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch, write_once

p=argparse.ArgumentParser();p.add_argument('--origin',type=int,choices=[210,211,212,213]);p.add_argument('--coordinator',action='store_true');p.add_argument('--detach',action='store_true');a=p.parse_args()
assert os.getuid()==1005
base=ROOT/'outputs/future_accuracy_2026-11-22';assert SOURCE==base/'source01'
cfg=json.loads((SOURCE/'configs/future-accuracy-2026-11-22.json').read_text())
assert cfg['maximum_generation_calls']==74 and cfg['origin_timeout_seconds']==900 and cfg['new_simulator_trials']==0
freeze=json.loads((base/'freeze01.json').read_text())
assert all(sha256_file(SOURCE/n)==h for n,h in freeze['source_sha256'].items())
assert all(sha256_file(base/'input'/n)==h for n,h in freeze['input_sha256'].items())
assert sha256_file(SOURCE/'configs/assets.lock.json')==sha256_file(ROOT/'configs/assets.lock.json')
if a.detach:
    assert not a.origin and not a.coordinator
    job,_=launch(ROOT/'outputs/jobs','fa01-coordinator',[sys.executable,str(Path(__file__).resolve()),'--coordinator'],4200,ROOT,SOURCE/'scripts/run_job.py',detach=True)
    print(json.dumps({'job':str(job),'tmux_session':'wmd-fa01-coordinator'}));sys.exit(0)
if a.coordinator:
    assert not a.origin
    start=time.monotonic();stages=[];status='completed'
    for wave in ((210,211),(212,213)):
        if (base/'PAUSE').exists():status='paused';break
        processes=[(o,subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--origin',str(o)])) for o in wave]
        results=[{'origin':o,'exit_code':proc.wait()} for o,proc in processes];stages.extend(results)
        if any(x['exit_code'] for x in results):status='stopped';break
    write_once(base/'coordinator-result.json',{'status':status,'stages':stages,'seconds':time.monotonic()-start,'new_simulator_trials':0})
    sys.exit(0 if status in ('completed','paused') else 1)
assert a.origin and not (base/'PAUSE').exists()
gpu=cfg['gpu_by_origin'][str(a.origin)]
lock=(ROOT/'tmp'/f'gpu-{gpu}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
checks=[];quiet=0
for attempt in range(12):
    row=subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
    uuid,used,util=[x.strip() for x in row.split(',')]
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    excluded=uuid in json.loads((ROOT/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
    idle=not excluded and int(used)<=512 and int(util)==0 and uuid not in apps
    checks.append({'gpu':row,'apps':apps,'idle':idle,'time':time.time()})
    quiet=quiet+1 if idle else 0
    if quiet==3:break
    time.sleep(5)
write_once(base/f'admission-e{a.origin}.json',{'checks':checks,'admitted':quiet==3})
assert quiet==3,'No three fresh quiet GPU checks within bounded admission window'
image=ROOT/'containers/sif/pytorch-2.7.0-cu126.sif';identity=json.loads(image.with_suffix('.json').read_text());assert sha256_file(image)==identity['sif_sha256']
env=ROOT/'containers/python/cosmos-torch270-v4';upstream=ROOT/'containers/source/cosmos-policy-reference-v3'
assert sha256_file(upstream/'cosmos_policy/experiments/robot/cosmos_utils.py')==cfg['installed_cosmos_utils_sha256']
out=base/f'e{a.origin}';out.mkdir();work=ROOT/'tmp'/f'fa01-e{a.origin}';work.mkdir()
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--pwd','/workspace','--workdir',str(work),'--net','--network','none','--nv']
binds=[(SOURCE/'src','/workspace/src'),(SOURCE/'configs','/workspace/configs'),(SOURCE/'diagnostics/future_accuracy_2026-11-22','/workspace/worker'),
    (env,'/opt/wmd-python'),(base/'input','/inputs'),(out,'/out'),(upstream,'/opt/cosmos-policy'),
    (ROOT/'external/robocasa-cosmos-policy','/opt/robocasa'),(ROOT/'external/robosuite','/opt/robosuite'),(ROOT/'models','/models')]
for src,dest in binds:
    assert src.is_dir();cmd+=['--bind',f'{src}:{dest}:'+('rw' if dest=='/out' else 'ro')]
envs=['PYTHONPATH=/workspace/src:/opt/cosmos-policy:/opt/robocasa:/opt/robosuite','WMD_REFERENCE_DTYPE=bfloat16','PYTHONDONTWRITEBYTECODE=1',
    'OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','HF_HUB_DISABLE_IMPLICIT_TOKEN=1',
    'HF_HOME=/out/hf','PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels','MPLCONFIGDIR=/tmp/mpl',f'CUDA_VISIBLE_DEVICES={gpu}',f'WMD_ORIGIN={a.origin}']
envfile=out/'container.env';envfile.write_text('\n'.join(envs)+'\n');cmd+=['--env-file',str(envfile),str(image),'/opt/wmd-python/bin/python','-B','/workspace/worker/worker.py']
write_once(out/'provenance.json',{'gpu_before':row,'gpu':gpu,'source_snapshot':str(SOURCE),'freeze_sha256':sha256_file(base/'freeze01.json'),
    'worker_sha256':sha256_file(SOURCE/'diagnostics/future_accuracy_2026-11-22/worker.py'),'sif_sha256':identity['sif_sha256'],'python_runtime_sha256':sha256_file(env/'provenance.json')})
cpus=sorted(os.sched_getaffinity(0));offset=2*(gpu-1);os.sched_setaffinity(0,cpus[offset:offset+2])
os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
job,result=launch(ROOT/'outputs/jobs',f'fa01-e{a.origin}',cmd,895,ROOT,SOURCE/'scripts/run_job.py')
write_once(out/'gpu-after.json',{'snapshot':subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True)})
print(json.dumps({'origin':a.origin,'job':str(job),'result':result}));sys.exit(0 if result['state']=='succeeded' else 1)
