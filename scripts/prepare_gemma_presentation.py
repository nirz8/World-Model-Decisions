"""Freeze a small public factorial pack from the completed canonical-image bank."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.gemma_judge import PROMPT
from wmd.gemma_presentation import STILL_PROMPT

old=ROOT/'outputs/gemma_judge_2026-11-10';base=ROOT/'outputs/gemma_presentation_2026-11-10'
config=ROOT/'configs/gemma-presentation-2026-11-10.json';cfg=json.loads(config.read_text())
base.mkdir();dest=base/'input';dest.mkdir();images=dest/'images';images.mkdir()
prior=json.loads((old/'audit-input/pack.json').read_text());byid={c['id']:c for c in prior['cases']}
keys={k['source']:k for k in json.loads((old/'private-key.json').read_text())['audit']}
cases=[];private=[]
for name in cfg['sources']:
    key=keys[name];original=byid[key['id']]
    for condition in cfg['conditions']:
        cid=hashlib.sha256(('presentation-v1:'+name+':'+condition).encode()).hexdigest()[:24]
        case={k:copy.deepcopy(original[k]) for k in ('views','frame_indices')}
        case.update(id=cid,condition=condition);cases.append(case)
        private.append(dict(key,id=cid,condition=condition,baseline_id=key['id']))
guards=[]
for name in ('black','missing-final212'):
    guards.append({'id':hashlib.sha256(('guard:'+name).encode()).hexdigest()[:24],
                   'views':copy.deepcopy(byid[keys[name]['id']]['views'])})
missing=copy.deepcopy(byid[keys['released212']['id']]['views']);missing[0][-1]=None
guards.append({'id':hashlib.sha256(b'guard:one-missing-final').hexdigest()[:24],'views':missing})
for c in cases+guards:
    for view in c['views']:
        for d in view:
            if d is None:continue
            src=old/'image-store'/d['file'];assert sha256_file(src)==d['sha256']
            if not (images/d['file']).exists():shutil.copy2(src,images/d['file'])
pack={'schema':'wmd.gemma-presentation-input.v1',
      'prompt_sha256':{k:hashlib.sha256(p.encode()).hexdigest() for k,p in [('video',PROMPT),('stills',STILL_PROMPT)]},
      'cases':cases,'guards':guards}
def write(path,x):
    with path.open('x') as f:json.dump(x,f,indent=2);f.write('\n')
write(dest/'pack.json',pack);write(base/'private-key.json',private)
baseline={r['source']:r for r in json.loads((old/'answers.json').read_text())['cases']}
write(base/'baseline.json',{'condition':'video70','cases':[baseline[n] for n in cfg['sources']],
                         'original_answers_sha256':sha256_file(old/'answers.json')})
write(base/'freeze.json',{'config_sha256':sha256_file(config),'pack_sha256':sha256_file(dest/'pack.json'),
    'private_key_sha256':sha256_file(base/'private-key.json'),'baseline_sha256':sha256_file(base/'baseline.json'),
    'original_suite_sha256':sha256_file(old/'suite.json'),'original_reference_sha256':sha256_file(old/'reference-audit.json'),
    'source_sha256':{p:sha256_file(ROOT/p) for p in ['src/wmd/gemma_presentation.py','src/wmd/gemma_judge.py',
        'diagnostics/gemma_presentation_2026-11-10/worker.py','scripts/run_gemma_presentation_dgx.py',
        'docs/GEMMA_PRESENTATION_DIAGNOSTIC_2026-11-10.md']},'requests':len(cases),'guards':len(guards)})
print(json.dumps({'requests':len(cases),'guards':len(guards),'pack_sha256':sha256_file(dest/'pack.json')}))
