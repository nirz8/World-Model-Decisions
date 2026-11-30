"""Run the saved-case worker in the existing offline DGX environment."""
from pathlib import Path
import hashlib,json,fcntl,subprocess,os,time,sys
gpu=int(sys.argv[1])
assert gpu in (2,3)

ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions')
B=Path(__file__).resolve().parent
assert B==ROOT/'outputs/grasp_views_2026-11-22'
def sha(p):
    with p.open('rb') as f:
        h=hashlib.sha256()
        while block:=f.read(1024*1024):h.update(block)
        return h.hexdigest()
def read(p):return json.loads(p.read_text())
assert all(sha(B/n)==h for n,h in read(B/'freeze.json').items())
prior=ROOT/'outputs/future_accuracy_2026-11-22';source=prior/'source01'
assert all(sha(source/n)==h for n,h in read(prior/'freeze01.json')['source_sha256'].items())
image=ROOT/'containers/sif/pytorch-2.7.0-cu126.sif'
assert sha(image)==read(image.with_suffix('.json'))['sif_sha256']
upstream=ROOT/'containers/source/cosmos-policy-reference-v3'
assert sha(upstream/'cosmos_policy/experiments/robot/cosmos_utils.py')==read(source/'configs/future-accuracy-2026-11-22.json')['installed_cosmos_utils_sha256']
with (ROOT/f'tmp/gpu-{gpu}.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    checks=[]
    for i in range(3):
        state=subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
        uuid,mem,util=map(str.strip,state.split(','))
        apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid','--format=csv,noheader'],text=True)
        assert uuid not in read(ROOT/'configs/dgx-exclusions.json')['excluded_gpu_uuids'] and uuid not in apps and int(mem)<=512 and int(util)==0
        checks.append(state)
        if i<2:time.sleep(3)
    out=B/f'result-{gpu}';out.mkdir()
    (out/'admission.json').write_text(json.dumps(checks))
    work=ROOT/f'tmp/wmd-grasp-views-01-{gpu}';work.mkdir()
    env=out/'container.env'
    env.write_text((prior/'e210/container.env').read_text().replace('CUDA_VISIBLE_DEVICES=2',f'CUDA_VISIBLE_DEVICES={gpu}'))
    cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--pwd','/workspace','--workdir',str(work),'--net','--network','none','--nv']
    binds=[(source/'src','/workspace/src'),(source/'configs','/workspace/configs'),(B/'worker.py','/workspace/worker.py'),(B/'previous_worker.py','/workspace/previous_worker.py'),(B/'input','/inputs'),(upstream,'/opt/cosmos-policy'),(ROOT/'containers/python/cosmos-torch270-v4','/opt/wmd-python'),(ROOT/'external/robocasa-cosmos-policy','/opt/robocasa'),(ROOT/'external/robosuite','/opt/robosuite'),(ROOT/'models','/models'),(out,'/out')]
    for local,mount in binds: cmd+=['--bind',f'{local}:{mount}:'+('rw' if mount=='/out' else 'ro')]
    cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,cpus[2*(gpu-1):2*gpu])
    os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
    subprocess.run(cmd+['--env-file',str(env),str(image),'/opt/wmd-python/bin/python','-B','/workspace/worker.py'],check=True)
