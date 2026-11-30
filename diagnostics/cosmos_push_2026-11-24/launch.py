"""Run one bounded worker in the existing offline reference environment."""
import fcntl,json,os,subprocess,sys,time
from pathlib import Path
root=Path('/raid/users_data/nsassy/World-Model-Decisions')
base=root/'outputs/cosmos_push_2026-11-24'
mode,gpu=sys.argv[1],int(sys.argv[2])
assert mode in ('codec','embed','predict') and gpu in (2,3)
out=base/(mode+str(gpu));out.mkdir(exist_ok=True)
lock=(root/'tmp'/f'gpu-{gpu}.lock').open('a')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
excluded=json.loads((root/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
for check in range(3):
    row=subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
    uuid,mem,util=[x.strip() for x in row.split(',')]
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    assert uuid not in excluded and int(mem)<=512 and int(util)==0 and uuid not in apps,row
    if check<2:time.sleep(3)
source=root/'outputs/future_accuracy_2026-11-22/source01'
binds={source/'src':'/workspace/src',source/'configs':'/workspace/configs',base/'code':'/code',
       root/'containers/python/cosmos-torch270-v4':'/opt/wmd-python',root/'containers/source/cosmos-policy-reference-v3':'/opt/cosmos-policy',
       root/'external/robocasa-cosmos-policy':'/opt/robocasa',root/'external/robosuite':'/opt/robosuite',root/'models':'/models'}
if mode=='codec':binds[base/'codec-input']='/inputs'
elif mode=='embed':binds[base/'t5']='/encoder'
else:binds.update({base/'predict-input':'/inputs',base/'embed3':'/text'})
work=root/'tmp'/f'cosmos-push-{mode}{gpu}';work.mkdir(exist_ok=True)
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--pwd','/workspace','--workdir',str(work),'--net','--network','none','--nv']
for src,dest in binds.items():
    assert src.is_dir(),src
    cmd+=['--bind',f'{src}:{dest}:ro']
cmd+=['--bind',f'{out}:/out:rw']
for env in ['PYTHONPATH=/workspace/src:/opt/cosmos-policy:/opt/robocasa:/opt/robosuite:/code','WMD_REFERENCE_DTYPE=bfloat16','PYTHONDONTWRITEBYTECODE=1','OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','HF_HOME=/tmp/hf','MPLCONFIGDIR=/tmp/mpl',f'CUDA_VISIBLE_DEVICES={gpu}']:
    cmd+=['--env',env]
cmd+=[str(root/'containers/sif/pytorch-2.7.0-cu126.sif'),'/opt/wmd-python/bin/python','-Bu',f'/code/{mode}.py',str(gpu)]
(out/'launch.json').write_text(json.dumps(dict(binds={str(k):v for k,v in binds.items()},gpu=row,mode=mode,time=time.time()),indent=2))
run=subprocess.run(cmd,cwd=root,timeout=5400)
(out/'status.txt').write_text(str(run.returncode)+'\n')
sys.exit(run.returncode)
