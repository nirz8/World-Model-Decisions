"""Sequential finite allocation; no automatic retries or semantic result gate."""
import json
from pathlib import Path
import subprocess
import sys
import time
source=Path(__file__).resolve().parents[1]
base=Path('/raid/users_data/nsassy/World-Model-Decisions/outputs/fixed_action_forecast_2026-11-11')
start=time.monotonic();stages=[]
for stage in ('e210-02','e211','e212','e213'):
    r=subprocess.run([sys.executable,str(source/'scripts/run_fixed_forecast_dgx.py'),'--source',str(source),'--stage',stage])
    stages.append({'stage':stage,'exit_code':r.returncode})
    if r.returncode:break
result={'status':'completed' if len(stages)==4 and all(x['exit_code']==0 for x in stages) else 'stopped',
        'stages':stages,'seconds':time.monotonic()-start}
with (base/'coordinator-result02.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
sys.exit(0 if result['status']=='completed' else 1)
