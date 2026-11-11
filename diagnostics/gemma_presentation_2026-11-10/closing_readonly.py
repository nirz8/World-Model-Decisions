"""Read-only terminal and selected-GPU closing audit, run on the DGX host."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess

root=Path('/raid/users_data/nsassy/World-Model-Decisions')
jobs={n:json.loads((root/'outputs/jobs'/('gemmapres-20261110-'+n)/'result.json').read_text())
      for n in ('audit','audit02','infer','infer-stills')}
assert all(j['state'] in ('succeeded','failed','timed_out','interrupted','launch_failed') for j in jobs.values())
rows=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu',
                              '--format=csv,noheader,nounits'],text=True)
apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid,used_memory',
                              '--format=csv,noheader,nounits'],text=True)
selected=[]
for row in rows.splitlines():
    i,uuid,used,util=[s.strip() for s in row.split(',')]
    if int(i) in (1,2,3):selected.append({'index':int(i),'uuid':uuid,'memory_MiB':int(used),'utilization_percent':int(util)})
idle=len(selected)==3 and all(g['memory_MiB']<=512 and g['utilization_percent']==0 and g['uuid'] not in apps for g in selected)
report={'at':datetime.now(timezone.utc).isoformat(),'jobs':jobs,'selected_gpus':selected,
        'selected_gpus_idle':idle,'all_gpu_snapshot':rows,'all_compute_apps':apps,
        'excluded_gpu_uuids':json.loads((root/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']}
print(json.dumps(report,indent=2));assert idle
