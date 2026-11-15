"""Read-only bounded follower; copies terminal saved-plan artifacts, never launches work."""
import json,shlex,subprocess,tarfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'outputs/action_encoding_2026-11-15'
MIRROR=BASE/'mirror';MIRROR.mkdir(exist_ok=True)
SSH=['ssh','-o','ControlPath=none','-o','ControlMaster=no','-o','BatchMode=yes','-o','ConnectTimeout=12','lab-dgx']
REMOTE='/raid/users_data/nsassy/World-Model-Decisions/outputs/action_encoding_2026-11-15'
STAGES=('e210-02','e211-02','e212','e213')
SCRIPT='''from pathlib import Path
import json,subprocess
r=Path('/raid/users_data/nsassy/World-Model-Decisions');b=r/'outputs/action_encoding_2026-11-15'
out={'stages':{},'jobs':{}}
for stage in ('e210-02','e211-02','e212','e213'):
 p=b/stage;row={}
 if p.exists():
  ps=sorted(p.glob('progress*.json'))
  if ps:row.update(json.loads(ps[-1].read_text()))
  row['requests']=len(list(p.glob('request*.json')))
  for n in ('completed.json','failure.json'):
   if (p/n).exists():row[n]=json.loads((p/n).read_text())
 out['stages'][stage]=row
for job in ('ae01-coordinator','ae01-preflight','ae02-coordinator','ae02-preflight02','ae02-e210','ae02-e211','ae03-coordinator','ae03-e210-02','ae03-e211-02','ae03-e212','ae03-e213','ae03-resume-e212'):
 p=r/'outputs/jobs'/job/'result.json'
 if p.exists():out['jobs'][job]=json.loads(p.read_text())
if (b/'coordinator-result.json').exists():out['coordinator']=json.loads((b/'coordinator-result.json').read_text())
if 'ae03-coordinator' in out['jobs']:
 out['gpus']=subprocess.check_output(['nvidia-smi','-i','2,3','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True)
 out['compute_apps']=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
print(json.dumps(out))
'''

def fetch(names,tag):
    archive=BASE/(tag+'.tar.gz')
    if archive.exists():return
    cmd='tar -cz -C '+shlex.quote(REMOTE)+' '+' '.join(shlex.quote(n) for n in names)
    with archive.open('xb') as f:subprocess.run(SSH+[cmd],stdout=f,check=True,timeout=180)
    with tarfile.open(archive,'r:gz') as t:t.extractall(MIRROR,filter='data')

fetch(['input','source04','freeze04.json','sealed-variants03.json','preflight02','preflight','e210','e211','preserved-coordinator-result01.json','coordinator-result-preservation.json'],'metadata')
copied=set();last=None;start=time.monotonic()
while time.monotonic()-start<5400:
    r=subprocess.run(SSH+['python3 -c '+shlex.quote(SCRIPT)],capture_output=True,text=True,timeout=20,check=True)
    status=json.loads(r.stdout);(BASE/'progress.json').write_text(json.dumps(status,indent=2)+'\n')
    brief={s:{k:v for k,v in row.items() if k in ('forecasts_completed','generation_calls','requests')} for s,row in status['stages'].items()}
    brief['terminal_jobs']=len(status['jobs'])
    if brief!=last:print(json.dumps(brief),flush=True);last=brief
    for s,row in status['stages'].items():
        if s not in copied and ('completed.json' in row or 'failure.json' in row):
            fetch([s],s);copied.add(s);print('Copied terminal '+s,flush=True)
    terminal_core=all('completed.json' in status['stages'][s] or 'failure.json' in status['stages'][s] for s in STAGES)
    if 'ae03-coordinator' in status['jobs'] and terminal_core and 'ae03-resume-e212' in status['jobs']:
        if 'coordinator' in status:fetch(['coordinator-result.json'],'final-coordinator')
        fetch(['resume-unlaunched-e212.json'],'resumed-unlaunched-slot')
        if (MIRROR/'closing.json').exists() and not (MIRROR/'closing-initial-coordinator.json').exists():
            (MIRROR/'closing.json').rename(MIRROR/'closing-initial-coordinator.json')
        (MIRROR/'closing.json').write_text(json.dumps(status,indent=2)+'\n')
        print(json.dumps({'finished':True,'coordinator':status.get('coordinator'),'core_stages_copied':sorted(copied),'jobs':status['jobs'],'gpus':status.get('gpus')}),flush=True)
        break
    time.sleep(20)
else:raise TimeoutError('Bounded follower deadline; no work launched or retried')
