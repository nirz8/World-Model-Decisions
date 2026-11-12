"""Private saved-input/source inventory; no model or simulator execution."""
import json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.grasp_approaches import ORIGINS,require_protocol
from wmd.pilot_exchange import publish
assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
assert not subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip()
p=json.loads((ROOT/'configs/grasp-approaches-2026-11-12.json').read_text());require_protocol(p)
base=ROOT/'outputs/grasp_approaches_2026-11-12';base.mkdir();incoming=base/'source-input';incoming.mkdir()
for n in ('observations','candidates'):(incoming/n).mkdir()
shutil.copyfile(ROOT/'models/policy/robocasa_dataset_statistics.json',incoming/'action-stats.json')
old=ROOT/p['source_run'];r=json.loads((old/'result.json').read_text());assert r['status']=='completed' and r['summary']['unknown']==0
old_allocation=json.loads((old.parent/'allocation.json').read_text());priors=old_allocation['prior_results_sha256']
assert all(sha256_file(ROOT/n)==h for n,h in priors.items())
priors={**priors,p['source_run']+'/result.json':sha256_file(old/'result.json')}
cases=[]
for o in ORIGINS:
    info=r['origins'][str(o)];obs=info['anchor_observation'];plan=info['plans']['5'];candidate=plan['candidate']
    shutil.copytree(old/'observations'/obs,incoming/'observations'/obs);shutil.copytree(old/'candidates'/candidate,incoming/'candidates'/candidate)
    cases.append({'origin':o,'observation':obs,'candidate':candidate,'input_digest':info['anchor_manifest']['digest'],'candidate_digest':plan['manifest']['digest']})
publish(incoming/'pack.json',{'schema':'wmd.grasp-approach-source.v1','cases':cases})
files=subprocess.check_output(['git','ls-files','src','scripts','configs','diagnostics/grasp_approaches_2026-11-12','docs/GRASP_APPROACHES_2026-11-12.md'],cwd=ROOT,text=True).splitlines()
publish(base/'allocation.json',{'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    'protocol_sha256':sha256_file(ROOT/'configs/grasp-approaches-2026-11-12.json'),'source_sha256':{n:sha256_file(ROOT/n) for n in files},
    'source_input_sha256':{str(n.relative_to(incoming)):sha256_file(n) for n in sorted(incoming.rglob('*')) if n.is_file()},'prior_results_sha256':priors})
print(json.dumps({'source_files':len(files),'prior_results':len(priors),'cases':len(cases)}))
