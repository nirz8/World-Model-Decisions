"""Construct the pinned diagnostic SIF; invoke through the bounded host runner."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity')
os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
identity=json.loads((ROOT/'configs/dgx-torch-image.lock.json').read_text())
image=ROOT/'containers/sif/pytorch-2.7.0-cu126.sif'
assert not image.exists(), 'Never overwrite an existing or incomplete image'
subprocess.run(['nice','-n','10','singularity','build','--notest',str(image),identity['uri']],check=True)
identity.update(sif_sha256=sha256_file(image),sif_bytes=image.stat().st_size)
with image.with_suffix('.json').open('x') as f:json.dump(identity,f,indent=2)
print(json.dumps(identity))
