import hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
root=Path('/raid/users_data/nsassy/World-Model-Decisions')
run=root/'outputs/coffee_sampling_2026-11-11/sampling-01';r=json.loads((run/'result.json').read_text());assert r['status']=='completed'
names={p['job'] for p in r['model_phases']}|{x['sim_job'] for x in r['branches']+r['technical_controls']}
assert len(names)==21
names|={'coffee-sampling-20261111-01','coffee-sampling-export-20261111-01'}
jobs={n:json.loads((root/'outputs/jobs'/n/'result.json').read_text()) for n in sorted(names)}
assert all(j['state']=='succeeded' for j in jobs.values())
old=json.loads((root/'diagnostics/coffee_plan_comparison_2026-11-09/evidence/terminal-status.json').read_text())['earlier_result_sha256']
old['outputs/coffee_plan_comparison_2026-11-09/grasp-01/result.json']='d9b7ea946bd20f748a0a07e598e4baf94a06bad5425536e4afd303b36d4bd4a6'
assert all(hashlib.sha256((root/n).read_bytes()).hexdigest()==h for n,h in old.items())
rows=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True)
apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid,used_memory','--format=csv,noheader,nounits'],text=True)
selected=[]
for row in rows.splitlines():
 i,uuid,used,util=[s.strip() for s in row.split(',')]
 if int(i) in (1,2):selected.append({'index':int(i),'uuid':uuid,'memory_MiB':int(used),'utilization_percent':int(util)})
idle=len(selected)==2 and all(g['memory_MiB']<=512 and g['utilization_percent']==0 and g['uuid'] not in apps for g in selected)
print(json.dumps({'at':datetime.now(timezone.utc).isoformat(),'source_commit':json.loads((run/'run.json').read_text())['source_commit'],
 'remote_jobs':jobs,'earlier_result_sha256_unchanged':old,'selected_gpus':selected,'selected_gpus_idle':idle,
 'all_gpu_snapshot':rows,'all_compute_apps':apps,'all_remote_jobs_terminal':True},indent=2));assert idle
