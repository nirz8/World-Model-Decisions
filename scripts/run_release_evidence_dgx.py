"""One finite isolated preparation, CPU transform, or fixed-scorer actual cross."""
import argparse,fcntl,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.release_comparison import ORIGINS,require_protocol,gpu_for_origin
from wmd.jobs import launch
p=argparse.ArgumentParser();p.add_argument('--stage',choices=['preflight','preprocess']+[f'{kind}-e{o}' for kind in ('prepare','post') for o in ORIGINS],required=True);a=p.parse_args()
assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
base=ROOT/'outputs/release_comparison_2026-11-15';cfg=json.loads((ROOT/'configs/release-comparison-2026-11-15.json').read_text());require_protocol(cfg)
allocation=json.loads((base/'allocation.json').read_text());assert allocation['protocol_sha256']==sha256_file(ROOT/'configs/release-comparison-2026-11-15.json')
assert all(sha256_file(ROOT/n)==h for n,h in allocation['source_sha256'].items()),'Changed allocated source'
gpu=a.stage not in ('preflight','preprocess');mode=a.stage.split('-')[0];origin=int(a.stage.rsplit('e',1)[-1]) if gpu else None
out=base/a.stage;out.mkdir();work=ROOT/'tmp'/('rc01-'+a.stage);work.mkdir()
if mode not in ('prepare','preflight'):assert json.loads((base/'collection/result.json').read_text())['status']=='completed'
incoming=base/'source-input' if mode in ('prepare','preflight') else base/'preprocess/input'
if mode in ('prepare','preflight'):assert all(sha256_file(incoming/n)==h for n,h in allocation['source_input_sha256'].items())
elif gpu:
    prep=json.loads((base/'preprocess/report.json').read_text());assert not prep['cuda_initialized'];assert all(sha256_file(incoming/n)==h for n,h in prep['input_sha256'].items())
if mode=='post':
    prepared=base/f'prepare-e{origin}'
    frozen=json.loads((base/'sealed-prepare.json').read_text())['prepared_sha256']
    assert all(sha256_file(base/n)==h for n,h in frozen.items()),'Pre-outcome predictions changed'
image=ROOT/'containers/sif/pytorch-2.7.0-cu126.sif';identity=json.loads(image.with_suffix('.json').read_text());assert sha256_file(image)==identity['sif_sha256']
env=ROOT/'containers/python/cosmos-torch270-v4';source=ROOT/'containers/source/cosmos-policy-reference-v3'
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--pwd','/workspace','--workdir',str(work),'--net','--network','none']
binds=[(ROOT/'src','/workspace/src'),(ROOT/'configs','/workspace/configs'),(ROOT/'diagnostics/release_comparison_2026-11-15','/workspace/diagnostics/release_comparison_2026-11-15'),(env,'/opt/wmd-python'),(source,'/opt/cosmos-policy' if gpu else '/source')]
if gpu:binds += [(incoming,'/inputs'),(ROOT/'models','/models'),(ROOT/'external/robocasa-cosmos-policy','/opt/robocasa'),(ROOT/'external/robosuite','/opt/robosuite')]
elif mode=='preflight':binds += [(incoming,'/inputs')]
else:binds += [(base/'collection','/collection')]
if mode=='post':binds += [(prepared,'/prepared')]
for orig,dest in binds:assert orig.is_dir();cmd+=['--bind',f'{orig}:{dest}:ro']
cmd+=['--bind',f'{out}:/out:rw']
envs=['PYTHONPATH=/workspace/src:/opt/cosmos-policy:/opt/robocasa:/opt/robosuite','WMD_REFERENCE_DTYPE=bfloat16','PYTHONDONTWRITEBYTECODE=1','OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2',
    'HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','HF_HUB_DISABLE_IMPLICIT_TOKEN=1','HF_HOME=/out/hf','PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels','MPLCONFIGDIR=/tmp/mpl']
lock=None;before=None
if gpu:
    selected_gpu=gpu_for_origin(origin)
    lock=(ROOT/'tmp'/f'gpu-{selected_gpu}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    row=subprocess.check_output(['nvidia-smi','-i',str(selected_gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip();uuid,used,util=[x.strip() for x in row.split(',')]
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    assert uuid not in json.loads((ROOT/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids'] and int(used)<=512 and int(util)==0 and uuid not in apps
    before=row;cmd+=['--nv'];envs += ['CUDA_VISIBLE_DEVICES='+str(selected_gpu),'WMD_RC_MODE='+mode,'WMD_ORIGIN='+str(origin)]
else:envs+=['CUDA_VISIBLE_DEVICES=']
envfile=out/'container.env';envfile.write_text('\n'.join(envs)+'\n');cmd+=['--env-file',str(envfile)]
worker='model_worker.py' if gpu else ('preflight.py' if mode=='preflight' else 'preprocess.py');cmd+=[str(image),'/opt/wmd-python/bin/python','-B','/workspace/diagnostics/release_comparison_2026-11-15/'+worker]
(out/'provenance.json').write_text(json.dumps({'gpu_before':before,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    'protocol_sha256':sha256_file(ROOT/'configs/release-comparison-2026-11-15.json'),'worker_sha256':sha256_file(ROOT/'diagnostics/release_comparison_2026-11-15'/worker),'sif_sha256':identity['sif_sha256']},indent=2)+'\n')
available=sorted(os.sched_getaffinity(0));offset=(2*(selected_gpu-1)) if gpu else 6;os.sched_setaffinity(0,available[offset:offset+2]);os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
job,result=launch(ROOT/'outputs/jobs','rc01-'+a.stage,cmd,1500 if gpu else 300,ROOT,ROOT/'scripts/run_job.py')
if gpu:(out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','-i',str(selected_gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True))
print(json.dumps({'job':str(job),'result':result}));sys.exit(0 if result['state']=='succeeded' else 1)
