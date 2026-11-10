"""Run one bounded judge-only stage; never mounts private grading keys."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--source', type=Path, required=True)
p.add_argument('--stage', choices=['cpu', 'download', 'development', 'test', 'plans'], required=True)
p.add_argument('--inputs', type=Path)
p.add_argument('--gpu', type=int, choices=[1, 2])
a = p.parse_args()
root = Path('/raid/users_data/nsassy/World-Model-Decisions')
assert os.getuid() == 1005 and root.is_dir()
source = a.source.resolve(strict=True)
assert source.is_relative_to(root)
sys.path.insert(0, str(source/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch

config = json.loads((source/'configs/roboreward-2026-11-10.json').read_text())
gpu_stage = a.stage in ('development', 'test', 'plans')
assert gpu_stage == (a.gpu is not None)
base = root/'outputs/roboreward_2026-11-10'
base.mkdir(exist_ok=True)
if gpu_stage or a.stage == 'cpu':
    assert json.loads((root/'outputs/jobs/robojudge-20261110-download/result.json').read_text())['state'] == 'succeeded'
if gpu_stage:
    assert json.loads((root/'outputs/jobs/robojudge-20261110-cpu/result.json').read_text())['state'] == 'succeeded'
    if a.stage != 'development':
        previous = base/('grade-development.json' if a.stage == 'test' else 'grade-test.json')
        gate = json.loads(previous.read_text())
        assert gate['real_control_gate'] is True and gate['protocol_sha256'] == sha256_file(source/'configs/roboreward-2026-11-10.json')
suffix = a.stage
out = base/suffix
out.mkdir()  # No overwrite/retry.
work = root/'tmp'/('robojudge-20261110-'+suffix)
work.mkdir()
image = root/'containers/sif/pytorch-2.7.0-cu126.sif'
identity = json.loads(image.with_suffix('.json').read_text())
assert sha256_file(image) == identity['sif_sha256']
env = root/'containers/python/cosmos-torch270-v4'
model = root/'models/judge-roboreward-8b-3a185b4'
if a.stage == 'download':
    model.mkdir()
if a.stage != 'download':
    assert model.is_dir()
cmd = ['singularity', 'exec', '--cleanenv', '--containall', '--no-home',
       '--no-mount', 'hostfs,bind-paths,cwd', '--pwd', '/workspace', '--workdir', str(work)]
if a.stage != 'download':
    cmd += ['--net', '--network', 'none']
for origin, target in [(source/'src', '/workspace/src'), (source/'diagnostics', '/workspace/diagnostics'),
                       (source/'configs', '/workspace/configs'), (env, '/opt/wmd-python')]:
    cmd += ['--bind', f'{origin}:{target}:ro']
cmd += ['--bind', f'{out}:/out:rw']
envs = ['PYTHONPATH=/workspace/src', 'PYTHONDONTWRITEBYTECODE=1', 'OMP_NUM_THREADS=2',
        'OPENBLAS_NUM_THREADS=2', 'MKL_NUM_THREADS=2', 'HF_HOME=/out/hf',
        'HF_HUB_DISABLE_IMPLICIT_TOKEN=1', 'TOKENIZERS_PARALLELISM=false',
        'PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels', 'MPLCONFIGDIR=/tmp/mpl']
if a.stage != 'download':
    envs += ['HF_HUB_OFFLINE=1', 'TRANSFORMERS_OFFLINE=1']
if a.inputs:
    incoming = a.inputs.resolve(strict=True)
    assert incoming.is_relative_to(base) and incoming.is_dir()
    assert {p.name for p in incoming.iterdir()} == {'pack.json', 'images'}
    cmd += ['--bind', f'{incoming}:/inputs:ro']
    if gpu_stage:
        from wmd.roboreward import validate_public
        pack = validate_public(json.loads((incoming/'pack.json').read_text()))
        assert len(pack['cases']) == config['calls_by_stage'][a.stage]
        suite = json.loads((base/'suite.json').read_text())
        assert suite['protocol_sha256'] == sha256_file(source/'configs/roboreward-2026-11-10.json')
        assert sha256_file(incoming/'pack.json') == suite['packs'][a.stage]['sha256']
if gpu_stage or a.stage in ('download','cpu'):
    cmd += ['--bind', f'{model}:/model:' + ('rw' if a.stage == 'download' else 'ro')]
lock, before = None, None
if gpu_stage:
    lock = (root/'tmp'/f'gpu-{a.gpu}.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    before = subprocess.check_output(['nvidia-smi','-i',str(a.gpu),
        '--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'], text=True).strip()
    uuid, used, util = [x.strip() for x in before.split(',')]
    excluded = json.loads((root/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
    apps = subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'], text=True)
    assert uuid not in excluded and int(used) <= 512 and int(util) == 0 and uuid not in apps
    cmd += ['--nv']
    envs += [f'CUDA_VISIBLE_DEVICES={a.gpu}']
else:
    envs += ['CUDA_VISIBLE_DEVICES=']
cmd += ['--env', ','.join(envs)]
cmd += [str(image)]
python = '/opt/wmd-python/bin/python'
diag = '/workspace/diagnostics/roboreward_2026-11-10/'
if a.stage == 'download':
    cmd += ['/opt/wmd-python/bin/hf','download',config['model']['id'],'--revision',config['model']['revision'],
            '--local-dir','/model','--include','*.json','*.txt','*.jinja','*.safetensors','--max-workers','2']
elif a.stage == 'cpu':
    cmd += [python, diag+'runtime_probe.py']
else:
    assert a.inputs
    cmd += [python, diag+'infer.py']
timeout = config['download_timeout_seconds'] if a.stage == 'download' else (config['gpu_timeout_per_stage'] if gpu_stage else config['cpu_timeout_seconds'])
provenance = {'stage':a.stage,'source_sha256':{str(f.relative_to(source)):sha256_file(f)
    for folder in ('src/wmd','diagnostics/roboreward_2026-11-10','configs')
    for f in (source/folder).glob('*.py' if folder != 'configs' else 'roboreward-*.json')},
    'protocol_sha256':sha256_file(source/'configs/roboreward-2026-11-10.json'),
    'sif_sha256':identity['sif_sha256'],'runtime_provenance_sha256':sha256_file(env/'provenance.json'),
    'gpu_before':before,'input_pack_sha256':sha256_file(a.inputs/'pack.json') if gpu_stage else None}
(out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:2])
os.environ['SINGULARITY_CACHEDIR'] = str(root/'cache/singularity')
os.environ['SINGULARITY_TMPDIR'] = str(root/'tmp')
job, result = launch(root/'outputs/jobs', 'robojudge-20261110-'+suffix, cmd, timeout, root,
                     source/'scripts/run_job.py')
if gpu_stage:
    (out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','-i',str(a.gpu),
        '--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True))
if a.stage == 'download':
    size = sum(f.stat().st_size for f in model.rglob('*') if f.is_file())
    (out/'storage.json').write_text(json.dumps({'bytes':size,'cap':config['download_max_bytes']}))
    assert size <= config['download_max_bytes']
print(json.dumps({'job':str(job),'result':result}))
sys.exit(0 if result['state'] == 'succeeded' else 1)
