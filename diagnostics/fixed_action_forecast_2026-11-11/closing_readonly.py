"""Independent terminal jobs, frozen sources/inputs and old-bank hash check."""
import hashlib
import json
from pathlib import Path
import subprocess
from datetime import datetime,timezone
root=Path('/raid/users_data/nsassy/World-Model-Decisions');base=root/'outputs/fixed_action_forecast_2026-11-11'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=['preprocess','e210','e210-02','e211','e212','e213','coordinator','coordinator02']
jobs={n:read(root/'outputs/jobs'/f'fixedforecast-20261111-{n}'/'result.json') for n in names if (root/'outputs/jobs'/f'fixedforecast-20261111-{n}'/'result.json').exists()}
assert len(jobs)==8 and all(j['state'] in ('succeeded','failed','timed_out','interrupted','launch_failed') for j in jobs.values())
assert jobs['e210']['state']=='failed' and jobs['coordinator']['state']=='failed'
assert all(jobs[n]['state']=='succeeded' for n in ('preprocess','e210-02','e211','e212','e213','coordinator02'))
gpu_seconds=sum(jobs[n]['elapsed_seconds'] for n in ('e210','e210-02','e211','e212','e213'));assert gpu_seconds<=4800
calls=sum(len(list((base/n).glob('request*.json'))) for n in ('e210','e210-02','e211','e212','e213'));assert calls==154
freezes=[]
for name in ('freeze.json','freeze02.json'):
    f=read(base/name);source=root/f['source_path']
    assert all(sha(source/n)==h for n,h in f['source_sha256'].items())
    assert all(sha(base/'input'/n)==h for n,h in f['input_sha256'].items())
    assert all(sha(base/'actual-preprocess-input'/n)==h for n,h in f['actual_preprocess_sha256'].items())
    assert sha(base/'private-key.json')==f['private_key_sha256']
    freezes.append({'name':name,'sha256':sha(base/name),'source_input_private_key_hashes_match':True})
old=read(root/'diagnostics/coffee_plan_comparison_2026-11-09/evidence/terminal-status.json')['earlier_result_sha256']
old.update({'outputs/coffee_plan_comparison_2026-11-09/grasp-01/result.json':'d9b7ea946bd20f748a0a07e598e4baf94a06bad5425536e4afd303b36d4bd4a6',
            'outputs/coffee_sampling_2026-11-11/sampling-01/result.json':'dcc8cd64d004fd05c10bea10815447dfedbc6369a9babb16143d38efe92b070e'})
assert all(sha(root/n)==h for n,h in old.items())
gpu=subprocess.check_output(['nvidia-smi','-i','2','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
uuid,used,util=[x.strip() for x in gpu.split(',')]
apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
idle=int(used)<=512 and int(util)==0 and uuid not in apps;assert idle
print(json.dumps({'at':datetime.now(timezone.utc).isoformat(),'remote_jobs':jobs,'all_jobs_terminal':True,
                  'gpu_job_seconds':gpu_seconds,'total_generation_calls':calls,'freezes':freezes,
                  'earlier_result_sha256_unchanged':old,'selected_gpu2':gpu,'selected_gpu_idle':idle},indent=2))
