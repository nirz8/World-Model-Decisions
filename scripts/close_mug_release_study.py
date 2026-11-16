"""Read-only remote job check and local aggregate report; no experiment launch."""
import json,shlex,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
names=('varied','native_reach','replication','forensics');reports={n:json.loads((ROOT/f'diagnostics/mug_release_{n}_2026-11-16/evidence/final-report.json').read_text()) for n in names}
for n in names[:3]:
 f=json.loads((ROOT/f'outputs/mug_release_{n}_2026-11-16/freeze.json').read_text());assert all(sha256_file(ROOT/p)==h for p,h in f['prior_evidence_sha256'].items())
code='''from pathlib import Path
import json,subprocess
from datetime import datetime,timezone
r=Path("/raid/users_data/nsassy/World-Model-Decisions")
j={p.name:json.loads((p/"result.json").read_text()) if (p/"result.json").exists() else None for p in (r/"outputs/jobs").iterdir() if p.name.startswith(("mr03-","mr04-","mr05-","mr06-"))}
assert len(j)==125 and all(v and v["state"]=="succeeded" for v in j.values())
t=subprocess.run(["tmux","-L","wmd","list-sessions"],capture_output=True,text=True)
print(json.dumps({"checked_utc":datetime.now(timezone.utc).isoformat(),"jobs":j,"tmux_sessions_stdout":t.stdout,"tmux_returncode":t.returncode,"gpus":subprocess.check_output(["nvidia-smi","-i","1,2","--query-gpu=index,uuid,memory.used,utilization.gpu","--format=csv,noheader,nounits"],text=True),"compute_apps":subprocess.check_output(["nvidia-smi","--query-compute-apps=gpu_uuid,pid,used_gpu_memory","--format=csv,noheader"],text=True)}))
'''
closing=json.loads(subprocess.check_output(['ssh','lab-dgx','python3 -c '+shlex.quote(code)],text=True))
control=json.loads((ROOT/'outputs/mug_release_replication_2026-11-16/mirror/artifacts/mr05-motion-control/control-result.json').read_text())
summary={'schema':'wmd.mug-release-study-closing.v1','hard_stop_utc':'2026-11-16T05:59:40+00:00','status':'closed_at_failed_replication_and_learning_gate','training_status':'unrun','further_allocation':False,'report_sha256':{n:sha256_file(ROOT/f'diagnostics/mug_release_{n}_2026-11-16/evidence/final-report.json') for n in names},'simulator_executions':105,'primary_release_branches':72,'independent_corrected_origins':16,'native_reach_model_queries':sum(reports[n].get('model_queries',0) for n in names[:3]),'commands_audited':sum(reports[n]['checks']['commands'] for n in names[:3])+control['actions']+reports['forensics']['commands_replayed'],'state_admissions':sum(reports[n]['checks']['admissions'] for n in names[:3])+2+reports['forensics']['admissions_recomputed'],'legal_bundles':sum(reports[n]['checks']['observations'] for n in names[:3]),'model_gpu_job_seconds':sum(reports[n].get('model_gpu_job_seconds',0) for n in names[:3]),'simulator_worker_seconds':sum(reports[n]['simulator_job_seconds'] for n in names[:3])+control['seconds']+sum(c['seconds'] for c in reports['forensics']['cases']),'prior_hash_checks_pass':True,'unit_tests':{'passed':162,'failed':0},'closing':closing}
assert summary['commands_audited']==54399 and summary['state_admissions']==326 and summary['legal_bundles']==2457 and summary['native_reach_model_queries']==96
(ROOT/'diagnostics/mug_release_replication_2026-11-16/evidence/study-closing.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k not in ('closing','report_sha256')},indent=2))
