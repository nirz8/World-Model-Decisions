"""Freeze a finite new-origin screen and its six-hour authorization window."""
import ast,json,shutil,subprocess,sys,tarfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.mug_release_varied import require_protocol
base=ROOT/'outputs/mug_release_varied_2026-11-16';base.mkdir();incoming=base/'input';incoming.mkdir()
cfg=json.loads((ROOT/'configs/mug-release-varied-2026-11-16.json').read_text());require_protocol(cfg)
(incoming/'protocol.json').write_text(json.dumps(cfg,indent=2)+'\n')
old=ROOT/'outputs/mug_release_servo_2026-11-16';source=old/'input/cases/e218-body_target/prefix.npz'
with np.load(source,allow_pickle=False) as z:reach=z['actions'][:96].copy()
assert reach.shape==(96,7);np.savez_compressed(incoming/'reach96.npz',actions=reach)
geometry=ROOT/'diagnostics/targeted_grasp_2026-11-12/evidence/tg02-geometry-report.json';shutil.copy2(geometry,incoming/'geometry.json')
m={'schema':'wmd.varied-common-input.v1','source_prefix384_sha256':sha256_file(source),'source_origin':218,'source_first_commands':96,'sha256':{n:sha256_file(incoming/n) for n in ('protocol.json','reach96.npz','geometry.json')}}
(incoming/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
files=list((ROOT/'src/wmd').rglob('*.py'))+[ROOT/n for n in ['scripts/run_job.py','scripts/run_mug_release_varied_dgx.py','diagnostics/mug_release_varied_2026-11-16/worker.py','configs/mug-release-varied-2026-11-16.json']]
snap=base/'source'
for p in files:
    if p.suffix=='.py':ast.parse(p.read_text())
    dest=snap/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
previous=json.loads((old/'freeze.json').read_text());priors=dict(previous['prior_evidence_sha256'])
for name in ('mug_release_opportunity_2026-11-16','mug_release_servo_2026-11-16'):
    for leaf in ('final-report.json','terminal-audit.json'):
        p=ROOT/'diagnostics'/name/'evidence'/leaf;priors[str(p.relative_to(ROOT))]=sha256_file(p)
freeze={'schema':'wmd.varied-screen-freeze.v1','source_commit_before_overlay':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
 'source_sha256':{str(p.relative_to(snap)):sha256_file(p) for p in snap.rglob('*') if p.is_file()},'input_sha256':{str(p.relative_to(incoming)):sha256_file(p) for p in incoming.rglob('*') if p.is_file()},'prior_evidence_sha256':priors,
 'authorization':'User16November: continue the suggested study, up to6hours, tmux persistence. This freeze allocates only8 new scripted prefixes and24branches+2replays; conditional local predictor/scorer training requires passed qualification and a separate freeze. No policy training or old closed-allocation replay.',
 'hard_stop_utc':cfg['hard_stop_utc'],'strongest_objections':['Scripted preparation is privileged, not frozen Cosmos competence; inherited96 commands may fail on new objects and all such cases are retained.','Eight unique origins are development only, not a powered effect estimate.','Static geometry may capture all opportunity; stop this local dynamics slice if it does. Privileged geometry diagnostic does not qualify legal visual perception.','Same continuation policy means different numerical commands, not literal-tail equality.','Candidate displacement is measured; failed attainment is never assumed successful.']}
assert all(sha256_file(ROOT/n)==h for n,h in priors.items());(base/'freeze.json').write_text(json.dumps(freeze,indent=2)+'\n')
with tarfile.open(base/'upload.tar.gz','w:gz') as t:
    for n in ('source','input','freeze.json'):t.add(base/n,arcname=n)
print(json.dumps({'source_files':len(freeze['source_sha256']),'input_files':len(freeze['input_sha256']),'prior_locks':len(priors),'upload_bytes':(base/'upload.tar.gz').stat().st_size,'hard_stop_utc':cfg['hard_stop_utc']}))
