"""Freeze one native-reach preparation correction after preserving mr03."""
import ast,json,shutil,subprocess,sys,tarfile
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.mug_release_native_reach import require_protocol
old=ROOT/'outputs/mug_release_varied_2026-11-16';report=ROOT/'diagnostics/mug_release_varied_2026-11-16/evidence/final-report.json'
r=json.loads(report.read_text());assert not r['learning_gate_pass'] and r['terminal_jobs']==35
base=ROOT/'outputs/mug_release_native_reach_2026-11-16';base.mkdir();incoming=base/'input';incoming.mkdir()
cfg=json.loads((ROOT/'configs/mug-release-native-reach-2026-11-16.json').read_text());require_protocol(cfg)
(incoming/'protocol.json').write_text(json.dumps(cfg,indent=2)+'\n');shutil.copy2(old/'input/geometry.json',incoming/'geometry.json')
m={'schema':'wmd.native-reach-common-input.v1','sha256':{n:sha256_file(incoming/n) for n in ('protocol.json','geometry.json')},'predecessor_report_sha256':sha256_file(report),'native_policy_seed':195,'native_joint_denoising_steps':5,'native_execute_steps':16,'maximum_queries':48}
(incoming/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
files=list((ROOT/'src/wmd').rglob('*.py'))+[ROOT/n for n in ['scripts/run_job.py','scripts/run_mug_release_native_reach_dgx.py','diagnostics/mug_release_native_reach_2026-11-16/worker.py','diagnostics/mug_release_native_reach_2026-11-16/model_worker.py','configs/mug-release-native-reach-2026-11-16.json','configs/assets.lock.json']]
snap=base/'source'
for p in files:
    if p.suffix=='.py':ast.parse(p.read_text())
    dest=snap/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
previous=json.loads((old/'freeze.json').read_text());priors=dict(previous['prior_evidence_sha256']);priors[str(report.relative_to(ROOT))]=sha256_file(report)
freeze={'schema':'wmd.native-reach-freeze.v1','created_utc':datetime.now(timezone.utc).isoformat(),'source_commit_before_overlay':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':{str(p.relative_to(snap)):sha256_file(p) for p in snap.rglob('*') if p.is_file()},'input_sha256':{str(p.relative_to(incoming)):sha256_file(p) for p in incoming.rglob('*') if p.is_file()},'prior_evidence_sha256':priors,
 'authorization':'Same six-hour user-authorized study. One bounded preparation correction: replace copied reach96 with state-matched frozen native reach96; same eight seeds, grasp/carry stages, perturbations, release candidates, native utility and gates. Prior34 simulator executions preserved. No policy training, model weights, state replacement, threshold relaxation or automatic second preparation repair.',
 'hard_stop_utc':cfg['hard_stop_utc'],'predecessor_report_sha256':sha256_file(report),'strongest_objections':['This remains development initialization diagnosis; a changed prefix changes the decision states and is a separate cohort, not a replacement result.','The96-command geometry grasp can still fail; no further automatic grasp/control/profile repair is allocated.','Privileged carry and geometry oracle do not qualify legal visual perception.','The full research gate, including fixed and geometry baselines, must pass before local predictor training.']}
assert all(sha256_file(ROOT/n)==h for n,h in priors.items());(base/'freeze.json').write_text(json.dumps(freeze,indent=2)+'\n')
with tarfile.open(base/'upload.tar.gz','w:gz') as t:
    for n in ('source','input','freeze.json'):t.add(base/n,arcname=n)
print(json.dumps({'source_files':len(freeze['source_sha256']),'input_files':len(freeze['input_sha256']),'prior_locks':len(priors),'maximum_model_calls':48,'simulator_jobs_maximum':34,'hard_stop_utc':cfg['hard_stop_utc']}))
