"""Freeze one independent replication, with no reinterpretation of old gates."""
import ast,json,shutil,subprocess,sys,tarfile
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.mug_release_replication import require_protocol
old=ROOT/'outputs/mug_release_native_reach_2026-11-16';report=ROOT/'diagnostics/mug_release_native_reach_2026-11-16/evidence/final-report.json';r=json.loads(report.read_text());assert r['terminal_jobs']==43 and not r['learning_gate_pass']
assert r['panel']['all_complete_origins']['actual64_future']['successes']>r['panel']['all_complete_origins']['privileged_current_geometry']['successes']
base=ROOT/'outputs/mug_release_replication_2026-11-16';base.mkdir();incoming=base/'input';incoming.mkdir();cfg=json.loads((ROOT/'configs/mug-release-replication-2026-11-16.json').read_text());require_protocol(cfg)
(incoming/'protocol.json').write_text(json.dumps(cfg,indent=2)+'\n');shutil.copy2(old/'input/geometry.json',incoming/'geometry.json')
ref=old/'mirror/artifacts/mr04-e222-prefix';m={'schema':'wmd.release-replication-input.v1','sha256':{n:sha256_file(incoming/n) for n in ('protocol.json','geometry.json')},'control_episode_sha256':sha256_file(ref/'episode.json'),'control_commands_sha256':sha256_file(ref/'commands.npz'),'predecessor_report_sha256':sha256_file(report)}
(incoming/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
files=list((ROOT/'src/wmd').rglob('*.py'))+[ROOT/n for n in ['scripts/run_job.py','scripts/run_mug_release_replication_dgx.py','diagnostics/mug_release_replication_2026-11-16/worker.py','diagnostics/mug_release_replication_2026-11-16/model_worker.py','diagnostics/mug_release_replication_2026-11-16/control_worker.py','configs/mug-release-replication-2026-11-16.json','configs/assets.lock.json']]
snap=base/'source'
for p in files:
 if p.suffix=='.py':ast.parse(p.read_text())
 dest=snap/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
prior=json.loads((old/'freeze.json').read_text())['prior_evidence_sha256'];prior[str(report.relative_to(ROOT))]=sha256_file(report)
f={'schema':'wmd.release-replication-freeze.v1','created_utc':datetime.now(timezone.utc).isoformat(),'source_commit_before_overlay':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':{str(p.relative_to(snap)):sha256_file(p) for p in snap.rglob('*') if p.is_file()},'input_sha256':{str(p.relative_to(incoming)):sha256_file(p) for p in incoming.rglob('*') if p.is_file()},'prior_evidence_sha256':prior,'hard_stop_utc':cfg['hard_stop_utc'],
 'authorization':'Continue user-authorized six-hour study: one bounded independent replication of the observed226 geometry-wrong/future-right effect. Fresh230–237 full-factorial cases, unchanged physical task/candidates; no outcome-selected replacement, amplitude/profile sweep or further automatic replication. Original8-state gate remains failed.',
 'prospective_method_correction':'Technical controller convergence tested once in empty-hand clear space. Nonattainment caused by contact stays a valid research outcome. This applies to the fresh replication only; original motion and learning grades preserved.',
 'strongest_objections':['Only one observed future-benefit origin so far; replication can fail and stops the learning allocation.','Analytic geometry and future-hand diagnostics are privileged; a legal visual comparator is not qualified.','Replicated geometry failure does not by itself establish that learned forecasts add value over direct history/action outcomes.','Any subsequent fit uses old+replication origins only as training/development; validation/test origins must be fresh and quarantined.']}
assert all(sha256_file(ROOT/n)==h for n,h in prior.items());(base/'freeze.json').write_text(json.dumps(f,indent=2)+'\n')
with tarfile.open(base/'upload.tar.gz','w:gz') as t:
 for n in ('source','input','freeze.json'):t.add(base/n,arcname=n)
print(json.dumps({'source_files':len(f['source_sha256']),'prior_locks':len(prior),'new_origins':8,'model_calls_maximum':48,'simulator_jobs_maximum':35,'hard_stop_utc':cfg['hard_stop_utc']}))
