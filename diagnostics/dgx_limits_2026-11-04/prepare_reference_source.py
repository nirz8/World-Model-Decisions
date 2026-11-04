"""Apply declared patches to an isolated source copy; leave upstream clean."""
import json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
source=ROOT/'external/cosmos-policy';target=ROOT/'containers/source/cosmos-policy-reference-v3'
pin='18a2accadf4e7a3531e56754102af5a24d2316da'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()==pin
assert not subprocess.check_output(['git','status','--porcelain'],cwd=source,text=True).strip()
shutil.copytree(source,target,symlinks=True,ignore=shutil.ignore_patterns('.git','__pycache__'))
patches=[]
for name in ['0001-defer-unused-training-checkpoints.patch','0002-dgx-torch-reference.patch','0005-defer-simulator-imports.patch','0006-defer-unused-reason-model.patch']:
 p=ROOT/'patches'/name;subprocess.run(['git','apply','--check',str(p)],cwd=target,check=True);subprocess.run(['git','apply',str(p)],cwd=target,check=True)
 patches.append({'name':name,'sha256':sha256_file(p)})
metadata={'source_commit':pin,'patches':patches,'scope':'explicit reference source; numerical/native parity unqualified'}
with (target/'wmd-patches.json').open('x') as f:json.dump(metadata,f,indent=2)
print(json.dumps(metadata))
