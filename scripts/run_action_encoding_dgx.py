"""Bounded saved-input inference allocation; no simulator capability or retries."""
import argparse,fcntl,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions')
SOURCE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(SOURCE/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch,write_once
from wmd.action_encoding import require_protocol

p=argparse.ArgumentParser();p.add_argument('--stage',choices=['preflight02','e210-02','e211-02','e212','e213']);p.add_argument('--coordinator',action='store_true');p.add_argument('--detach',action='store_true');a=p.parse_args()
assert os.getuid()==1005 and ROOT.is_dir()
base=ROOT/'outputs/action_encoding_2026-11-15';assert SOURCE==base/'source04'
cfg=json.loads((SOURCE/'configs/action-encoding-2026-11-15.json').read_text());require_protocol(cfg)
freeze=json.loads((base/'freeze04.json').read_text())
assert all(sha256_file(SOURCE/n)==h for n,h in freeze['source_sha256'].items())
assert all(sha256_file(base/'input'/n)==h for n,h in freeze['input_sha256'].items())
assert not a.stage or not (a.coordinator or a.detach)
assert (SOURCE/'configs/assets.lock.json').is_file()
assert sha256_file(SOURCE/'configs/assets.lock.json')==sha256_file(ROOT/'configs/assets.lock.json')
for e in (210,211):
 assert json.loads((base/f'e{e}/failure.json').read_text())['generation_calls']==0
 assert not list((base/f'e{e}').glob('request*.json'))
if a.detach:
    assert not a.coordinator
    job,result=launch(ROOT/'outputs/jobs','ae03-coordinator',[sys.executable,str(Path(__file__).resolve()),'--coordinator'],cfg['coordinator_timeout_seconds']-40,ROOT,SOURCE/'scripts/run_job.py',detach=True)
    print(json.dumps({'job':str(job),'detached':True}));sys.exit(0)
if a.coordinator:
    start=time.monotonic();stages=[]
    def command(stage):return [sys.executable,str(Path(__file__).resolve()),'--stage',stage]
    code=0;stages.append({'stage':'preflight02_reused','exit_code':0})
    if code==0:
        variants=base/'preflight02'
        sealed=json.loads((base/'sealed-variants03.json').read_text());assert all(sha256_file(variants/n)==h for n,h in sealed['files'].items())
        for wave in (('e210-02','e211-02'),('e212','e213')):
            processes=[(stage,subprocess.Popen(command(stage))) for stage in wave]
            results=[{'stage':stage,'exit_code':proc.wait()} for stage,proc in processes];stages.extend(results)
            if any(x['exit_code'] for x in results):break
    result={'status':'completed' if len(stages)==5 and all(x['exit_code']==0 for x in stages) else 'stopped',
        'stages':stages,'seconds':time.monotonic()-start,'new_simulator_trials':0}
    write_once(base/'coordinator-result.json',result);print(json.dumps(result));sys.exit(0 if result['status']=='completed' else 1)
assert a.stage
gpu=cfg['preflight_gpu'] if a.stage=='preflight02' else cfg['gpu_by_origin'][a.stage[1:].split('-')[0]]
if a.stage!='preflight02':
    assert json.loads((base/'preflight02/report.json').read_text())['status']=='completed'
    sealed=json.loads((base/'sealed-variants03.json').read_text())
    assert all(sha256_file(base/'preflight02'/n)==h for n,h in sealed['files'].items())
lock=(ROOT/'tmp'/f'gpu-{gpu}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
row=subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
uuid,used,util=[x.strip() for x in row.split(',')]
apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
assert uuid not in json.loads((ROOT/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids'] and int(used)<=512 and int(util)==0 and uuid not in apps
image=ROOT/'containers/sif/pytorch-2.7.0-cu126.sif';identity=json.loads(image.with_suffix('.json').read_text());assert sha256_file(image)==identity['sif_sha256']
env=ROOT/'containers/python/cosmos-torch270-v4';upstream=ROOT/'containers/source/cosmos-policy-reference-v3'
assert sha256_file(upstream/'cosmos_policy/experiments/robot/cosmos_utils.py')==cfg['installed_cosmos_utils_sha256']
out=base/a.stage;out.mkdir();work=ROOT/'tmp'/('ae03-'+a.stage);work.mkdir()
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--pwd','/workspace','--workdir',str(work),'--net','--network','none','--nv']
binds=[(SOURCE/'src','/workspace/src'),(SOURCE/'configs','/workspace/configs'),(SOURCE/'diagnostics/action_encoding_2026-11-15','/workspace/diagnostics/action_encoding_2026-11-15'),
    (env,'/opt/wmd-python'),(base/'input','/inputs'),(out,'/out')]
if a.stage!='preflight02':binds += [(upstream,'/opt/cosmos-policy'),(ROOT/'external/robocasa-cosmos-policy','/opt/robocasa'),(ROOT/'external/robosuite','/opt/robosuite'),(ROOT/'models','/models'),(base/'preflight02','/variants')]
for src,dest in binds:assert src.is_dir();cmd+=['--bind',f'{src}:{dest}:'+('rw' if dest=='/out' else 'ro')]
envs=['PYTHONPATH=/workspace/src:/opt/cosmos-policy:/opt/robocasa:/opt/robosuite','WMD_REFERENCE_DTYPE=bfloat16','PYTHONDONTWRITEBYTECODE=1',
    'OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','HF_HUB_DISABLE_IMPLICIT_TOKEN=1',
    'HF_HOME=/out/hf','PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels','MPLCONFIGDIR=/tmp/mpl',f'CUDA_VISIBLE_DEVICES={gpu}']
if a.stage!='preflight02':envs += ['WMD_ORIGIN='+a.stage[1:].split('-')[0]]
envfile=out/'container.env';envfile.write_text('\n'.join(envs)+'\n');cmd+=['--env-file',str(envfile)]
worker='preflight.py' if a.stage=='preflight02' else 'worker.py';cmd += [str(image),'/opt/wmd-python/bin/python','-B','/workspace/diagnostics/action_encoding_2026-11-15/'+worker]
write_once(out/'provenance.json',{'gpu_before':row,'gpu':gpu,'source_snapshot':str(SOURCE),'freeze_sha256':sha256_file(base/'freeze04.json'),
    'worker_sha256':sha256_file(SOURCE/'diagnostics/action_encoding_2026-11-15'/worker),'sif_sha256':identity['sif_sha256'],'python_runtime_sha256':sha256_file(env/'provenance.json')})
cpus=sorted(os.sched_getaffinity(0));offset=2*(gpu-1);os.sched_setaffinity(0,cpus[offset:offset+2]);os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
job,result=launch(ROOT/'outputs/jobs','ae03-'+a.stage,cmd,cfg['preflight_timeout_seconds']-5 if a.stage=='preflight02' else cfg['origin_timeout_seconds']-5,ROOT,SOURCE/'scripts/run_job.py')
(out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True))
print(json.dumps({'stage':a.stage,'job':str(job),'result':result}));sys.exit(0 if result['state']=='succeeded' else 1)
