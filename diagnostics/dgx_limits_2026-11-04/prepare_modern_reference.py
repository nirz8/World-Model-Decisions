"""Prepare the explicit reference source on5090 for same-image kernel comparison."""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
assert ROOT==Path('/home/nirsassy/SAIL/World-Model-Decisions') and os.getuid()==1006
source=ROOT/'external/cosmos-policy';target=ROOT/'containers/source/cosmos-policy-reference-v3'
pin='18a2accadf4e7a3531e56754102af5a24d2316da'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()==pin
assert not subprocess.check_output(['git','status','--porcelain'],cwd=source,text=True).strip()
shutil.copytree(source,target,symlinks=True,ignore=shutil.ignore_patterns('.git','__pycache__'))
patches=[]
for name in ['0001-defer-unused-training-checkpoints.patch','0002-dgx-torch-reference.patch','0005-defer-simulator-imports.patch','0006-defer-unused-reason-model.patch']:
 p=ROOT/'patches'/name;subprocess.run(['git','apply','--check',str(p)],cwd=target,check=True);subprocess.run(['git','apply',str(p)],cwd=target,check=True)
 patches.append({'name':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with (target/'wmd-patches.json').open('x') as f:json.dump({'source_commit':pin,'patches':patches,'scope':'explicit reference source; numerical/native parity unqualified'},f,indent=2)
print(str(target))
