"""Stage the explicit hard-reset context lifetime patch for qualification."""
import json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
source=ROOT/'external/robosuite';target=ROOT/'containers/source/robosuite-lifecycle'
pin='a071383d53568ab798eb315c0e95357911be922d'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()==pin
assert not subprocess.check_output(['git','status','--porcelain'],cwd=source,text=True).strip()
relative=Path('robosuite/environments/base.py');(target/relative.parent).mkdir(parents=True,exist_ok=False)
shutil.copy2(source/relative,target/relative)
patch=ROOT/'patches/0004-robosuite-hard-reset-cleanup.patch'
subprocess.run(['git','apply','--check',str(patch)],cwd=target,check=True);subprocess.run(['git','apply',str(patch)],cwd=target,check=True)
record={'source_commit':pin,'patch_sha256':sha256_file(patch),'module_sha256':sha256_file(target/relative)}
(target/'provenance.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
