"""Install a new package overlay; the existing CUDA/Torch environment is read-only."""
import hashlib
import importlib.metadata as md
import json
from pathlib import Path
import subprocess
import sys

config=json.loads(Path('/workspace/configs/gemma-judge-2026-11-10.json').read_text())
allowed={'transformers','huggingface-hub','regex'}
base={d.metadata['Name'].lower().replace('_','-'):d.version for d in md.distributions() if d.metadata.get('Name')}
constraints=Path('/out/base-constraints.txt')
constraints.write_text('\n'.join(f'{n}=={v}' for n,v in sorted(base.items()) if n not in allowed)+'\n')
cmd=[sys.executable,'-m','pip','install','--target','/overlay','--constraint',str(constraints),
     '--only-binary=:all:','--no-compile','--cache-dir','/out/pip-cache',
     '/wheel/transformers-5.5.0-py3-none-any.whl','huggingface-hub==1.5.0','regex==2025.11.3']
subprocess.run(cmd,check=True)
size=sum(p.stat().st_size for p in Path('/overlay').rglob('*') if p.is_file())
assert size<=config['runtime']['overlay_max_bytes']
overlay={d.metadata['Name']:d.version for d in md.distributions(path=['/overlay'])}
assert overlay['transformers']=='5.5.0'
files={str(p.relative_to('/overlay')):hashlib.sha256(p.read_bytes()).hexdigest()
       for p in Path('/overlay/transformers/models/gemma4').glob('*.py')}
Path('/overlay/provenance.json').write_text(json.dumps({'base_versions':base,'overlay_versions':overlay,
    'bytes':size,'gemma_source_sha256':files,
    'transformers_wheel_sha256':hashlib.sha256(Path('/wheel/transformers-5.5.0-py3-none-any.whl').read_bytes()).hexdigest(),
    'scope':'Pinned overlay only; no existing runtime, host CUDA or Torch mutation.'},indent=2)+'\n')
print(json.dumps({'overlay_bytes':size,'packages':overlay}))
