"""Read-only recomputation of frozen start/transport admission and repeat diagnostics."""
import gzip,hashlib,json,sys
from pathlib import Path
root=Path('/raid/users_data/nsassy/World-Model-Decisions');sys.path.insert(0,str(root/'src'))
from wmd.coffee_sampling import legal_delta
from wmd.comparison import admit_start
from wmd.comparison_execution import bundle
from wmd.pilot_rules import max_numeric_difference,without_images
run=root/'outputs/coffee_sampling_2026-11-11/sampling-01'
r=json.loads((run/'result.json').read_text());assert r['status']=='completed'
p=json.loads((run/'run.json').read_text())['protocol']
def state(path):
 with gzip.open(path/'initial-private-state.json.gz','rt') as f:private=json.load(f)
 return private,json.loads((path/'initial-physics.json').read_text())
checks=[];states={}
for row in r['technical_controls']+r['branches']:
 o=row['origin'];base=root/'outputs/dgx_limits_2026-11-04'/row['sim_job'];e=json.loads((base/'episode.json').read_text())
 prefix=json.loads((run/'prefixes'/f'origin{o}.json').read_text())
 names=[('initial','reset_check',prefix['initial_observation'],e['initial']['observation']),
        ('decision','decision_check',prefix['decision_observation'],e['decision']['observation'])]
 if row.get('technical_only'):names.append(('afterfirst','endpoint_check',r['origins'][str(o)]['baseline128_observation'],e['nominal32_receipt']['observation']))
 for folder,key,old,new in names:
  for name in (old,new):bundle(run/'observations'/name,'wmd.observation.v1')
  delta=legal_delta(run/'observations'/old/'observation.npz',run/'observations'/new/'observation.npz')
  result=admit_start(*state(run/'references'/f'origin{o}'/folder),*state(base/folder),delta,p)
  assert result==row[key] and result['development_admitted']
  checks.append({'job':row['sim_job'],'boundary':folder,**result})
 if not row.get('technical_only'):states[o,row['repeat']]=(state(base/'afterfirst'),e['nominal32_receipt']['observation'])
repeat=[]
for o in (210,211,212,213):
 reference,name=states[o,0]
 for i in (1,2):
  current,other=states[o,i];delta=legal_delta(run/'observations'/name/'observation.npz',run/'observations'/other/'observation.npz')
  repeat.append({'origin':o,'repeat':i,'nonimage_exact':without_images(reference[0])==without_images(current[0]),
   'physics_max_abs':max_numeric_difference(reference[1],current[1]),'legal_hashes_exact':reference[0]['legal_hashes']==current[0]['legal_hashes'],
   'raw_image_delta':delta,'scope':'descriptive endpoint repeatability, not a new post-outcome admission rule'})
print(json.dumps({'recomputed_frozen_admissions':len(checks),'expected_admissions':36,'all_match_recorded':True,
 'checks':checks,'twenty_endpoint_repeat_diagnostics':repeat,
 'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2))
assert len(checks)==36
