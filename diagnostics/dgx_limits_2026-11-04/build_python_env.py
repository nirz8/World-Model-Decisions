"""Build isolated inference dependencies inside the pinned SIF, without a GPU."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
image=ROOT/'containers/sif/pytorch-2.7.0-cu126.sif'
identity=json.loads(image.with_suffix('.json').read_text());assert sha256_file(image)==identity['sif_sha256']
target=ROOT/'containers/python/cosmos-torch270-v4';target.mkdir(parents=True,exist_ok=False)
work=ROOT/'tmp/dgx-python-env-04';work.mkdir()
cache=ROOT/'cache/pip';cache.mkdir(exist_ok=True)
os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd',
 '--pwd','/tmp','--workdir',str(work),'--bind',f'{ROOT / "docker"}:/requirements:ro',
 '--bind',f'{target}:/opt/wmd-python:rw','--bind',f'{cache}:/pip-cache:rw',
 '--env','PIP_CACHE_DIR=/pip-cache,PYTHONDONTWRITEBYTECODE=1,OMP_NUM_THREADS=2',str(image),'python','-c',
 "import subprocess,sys; subprocess.run([sys.executable,'-m','venv','--system-site-packages','/opt/wmd-python'],check=True); subprocess.run(['/opt/wmd-python/bin/python','-m','pip','install','-c','/requirements/dgx-model.constraints.txt','-r','/requirements/dgx-model.requirements.txt'],check=True); subprocess.run(['/opt/wmd-python/bin/python','-m','pip','install','--no-deps','megatron-core==0.14.0'],check=True); check=subprocess.run(['/opt/wmd-python/bin/python','-m','pip','check'],capture_output=True,text=True); open('/opt/wmd-python/pip-check.txt','w').write(check.stdout+check.stderr); assert not check.stderr and (check.returncode==0 or check.stdout.strip()=='megatron-core 0.14.0 has requirement numpy<2.0.0, but you have numpy 2.2.6.'), check.stdout+check.stderr; open('/opt/wmd-python/freeze.txt','w').write(subprocess.check_output(['/opt/wmd-python/bin/python','-m','pip','freeze'],text=True))"]
subprocess.run(cmd,check=True)
metadata={'base_sif_sha256':identity['sif_sha256'],'requirements_sha256':sha256_file(ROOT/'docker/dgx-model.requirements.txt'),
 'constraints_sha256':sha256_file(ROOT/'docker/dgx-model.constraints.txt'),'freeze_sha256':sha256_file(target/'freeze.txt'),
 'scope':'isolated diagnostic environment; not an upstream-frozen reproduction; no TE/FlashAttention/NATTEN installed'}
with (target/'provenance.json').open('x') as f:json.dump(metadata,f,indent=2)
print(json.dumps(metadata))
