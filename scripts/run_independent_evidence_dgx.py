"""Isolated setup, CPU split, or one bounded future-evidence comparison job."""
import argparse,fcntl,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.independent_cases import require_protocol
from wmd.jobs import launch
p=argparse.ArgumentParser();p.add_argument('--stage',choices=['setup','preprocess','e218','e219','e220','e221'],required=True);a=p.parse_args()
assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
base=ROOT/'outputs/independent_cases_2026-11-11';cfg=json.loads((ROOT/'configs/independent-cases-2026-11-11.json').read_text());require_protocol(cfg)
allocation=json.loads((base/'allocation.json').read_text())
assert allocation['protocol_sha256']==sha256_file(ROOT/'configs/independent-cases-2026-11-11.json')
assert all(sha256_file(ROOT/n)==h for n,h in allocation['source_sha256'].items()),'Changed allocated source'
gpu=a.stage!='preprocess';out=base/a.stage;out.mkdir();work=ROOT/'tmp'/('independent01-'+a.stage);work.mkdir()
if a.stage!='setup':
    assert json.loads((base/'indep-01/result.json').read_text())['status']=='completed'
    frozen=json.loads((base/'indep-01/run.json').read_text())['frozen_files']
    assert all(sha256_file(ROOT/n)==h for n,h in frozen.items()),'Changed frozen source'
if gpu:
    incoming=base/'setup-input' if a.stage=='setup' else base/'preprocess/input'
    if a.stage=='setup':assert all(sha256_file(incoming/n)==h for n,h in allocation['setup_input_sha256'].items())
    if a.stage!='setup':
        prep=json.loads((base/'preprocess/report.json').read_text());assert prep['cuda_initialized'] is False
        assert all(sha256_file(incoming/n)==h for n,h in prep['input_sha256'].items())
    pack=json.loads((incoming/'pack.json').read_text());assert all(set(x)=={'id','origin','plan_steps','observation','candidate','input_digest','candidate_digest','actual'} for x in pack['cases'])
    assert set(x.name for x in incoming.iterdir())==({'pack.json','observations','candidates'} if a.stage=='setup' else {'pack.json','observations','candidates','actuals','canonical'})
image=ROOT/'containers/sif/pytorch-2.7.0-cu126.sif';identity=json.loads(image.with_suffix('.json').read_text());assert sha256_file(image)==identity['sif_sha256']
env=ROOT/'containers/python/cosmos-torch270-v4';source=ROOT/'containers/source/cosmos-policy-reference-v3'
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--pwd','/workspace','--workdir',str(work),'--net','--network','none']
binds=[(ROOT/'src','/workspace/src'),(ROOT/'configs','/workspace/configs'),(ROOT/'diagnostics/independent_cases_2026-11-11','/workspace/diagnostics/independent_cases_2026-11-11'),(env,'/opt/wmd-python'),(source,'/opt/cosmos-policy' if gpu else '/source')]
if gpu:binds += [(incoming,'/inputs'),(ROOT/'models','/models'),(ROOT/'external/robocasa-cosmos-policy','/opt/robocasa'),(ROOT/'external/robosuite','/opt/robosuite')]
else:binds += [(base/'indep-01','/collection')]
for orig,dest in binds:assert orig.is_dir();cmd+=['--bind',f'{orig}:{dest}:ro']
cmd+=['--bind',f'{out}:/out:rw']
envs=['PYTHONPATH=/workspace/src:/opt/cosmos-policy:/opt/robocasa:/opt/robosuite','WMD_REFERENCE_DTYPE=bfloat16',
      'PYTHONDONTWRITEBYTECODE=1','OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2',
      'HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','HF_HUB_DISABLE_IMPLICIT_TOKEN=1','HF_HOME=/out/hf',
      'PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels','MPLCONFIGDIR=/tmp/mpl']
lock=None;before=None
if gpu:
    index=2;lock=(ROOT/'tmp'/f'gpu-{index}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    row=subprocess.check_output(['nvidia-smi','-i',str(index),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
    uuid,used,util=[s.strip() for s in row.split(',')];excluded=json.loads((ROOT/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    assert uuid not in excluded and int(used)<=512 and int(util)==0 and uuid not in apps
    before=row;cmd+=['--nv'];envs += ['CUDA_VISIBLE_DEVICES=2','WMD_EVIDENCE_MODE='+a.stage]
else:envs+=['CUDA_VISIBLE_DEVICES=']
envfile=out/'container.env';envfile.write_text('\n'.join(envs)+'\n');cmd+=['--env-file',str(envfile)]
worker='oracle_worker.py' if gpu else 'prepare_evaluation.py';cmd+=[str(image),'/opt/wmd-python/bin/python','-B','/workspace/diagnostics/independent_cases_2026-11-11/'+worker]
(out/'provenance.json').write_text(json.dumps({'gpu_before':before,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    'protocol_sha256':sha256_file(ROOT/'configs/independent-cases-2026-11-11.json'),'worker_sha256':sha256_file(ROOT/'diagnostics/independent_cases_2026-11-11'/worker),'sif_sha256':identity['sif_sha256']},indent=2)+'\n')
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2]);os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
timeout=300 if a.stage in ('setup','preprocess') else 900
job,result=launch(ROOT/'outputs/jobs','independent01-'+a.stage,cmd,timeout,ROOT,ROOT/'scripts/run_job.py')
if gpu:(out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','-i','2','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True))
print(json.dumps({'job':str(job),'result':result}));sys.exit(0 if result['state']=='succeeded' else 1)
