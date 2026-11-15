"""Read-only follower: copy terminal branches and closing metadata, never launch work."""
import json,shlex,subprocess,tarfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'outputs/mug_release_servo_2026-11-16';MIRROR=BASE/'mirror';MIRROR.mkdir(exist_ok=True)
ARCH=BASE/'archives';ARCH.mkdir(exist_ok=True)
REMOTE='/raid/users_data/nsassy/World-Model-Decisions/outputs/mug_release_servo_2026-11-16'
SSH=['ssh','-o','ControlPath=none','-o','ControlMaster=no','-o','BatchMode=yes','-o','ConnectTimeout=12','lab-dgx']
SCRIPT='''from pathlib import Path
import json,subprocess,hashlib
r=Path('/raid/users_data/nsassy/World-Model-Decisions');b=r/'outputs/mug_release_servo_2026-11-16'
out={'branches':{},'jobs':{}}
for p in sorted((b/'artifacts').glob('*')) if (b/'artifacts').exists() else []:
 ep=p/'episode.json'
 if ep.exists():
  d=json.loads(ep.read_text());out['branches'][p.name]={k:d.get(k) for k in ('origin','grasp','plan','repeat','status','success','actions_executed','seconds','error')}
 else:out['branches'][p.name]={'status':'running','commands':sum(1 for _ in (p/'steps.jsonl').open()) if (p/'steps.jsonl').exists() else 0}
for p in (r/'outputs/jobs').glob('mr02-*'):
 if (p/'result.json').exists():out['jobs'][p.name]=json.loads((p/'result.json').read_text())
if 'mr02-continuation' in out['jobs']:
 out['coordinator']=json.loads((b/'continuation-result.json').read_text());out['initial_coordinator']=json.loads((b/'coordinator-result.json').read_text())
 out['gpus']=subprocess.check_output(['nvidia-smi','-i','1,2','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True)
 out['compute_apps']=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
 f=json.loads((b/'freeze.json').read_text())
 def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 out['source_hashes_pass']=all(sha(b/'source'/n)==h for n,h in f['source_sha256'].items())
 out['input_hashes_pass']=all(sha(b/'input'/n)==h for n,h in f['input_sha256'].items())
print(json.dumps(out))
'''
def fetch(names,tag):
    path=ARCH/(tag+'-continuation.tar.gz')
    with path.open('xb') as f:subprocess.run(SSH+['tar -cz -C '+shlex.quote(REMOTE)+' '+' '.join(shlex.quote(x) for x in names)],stdout=f,check=True,timeout=180)
    with tarfile.open(path,'r:gz') as t:t.extractall(MIRROR,filter='data')
copied={p.name for p in ARCH.glob('mr02-*.tar.gz')};copied={x[:-7] for x in copied};previous=None;start=time.monotonic()
while time.monotonic()-start<7500:
    r=subprocess.run(SSH+['python3 -c '+shlex.quote(SCRIPT)],capture_output=True,text=True,check=True,timeout=20)
    d=json.loads(r.stdout);(BASE/'progress.json').write_text(json.dumps(d,indent=2)+'\n')
    completed=[n for n,x in d['branches'].items() if x['status']=='completed']
    summary={'completed':len(completed),'native_successes':sum(d['branches'][n]['success'] for n in completed),'terminal_jobs':len(d['jobs'])}
    if summary!=previous:print(json.dumps(summary),flush=True);previous=summary
    for name in d['branches']:
        if name not in copied and name in d['jobs']:
            fetch(['artifacts/'+name],name);copied.add(name)
    if 'mr02-continuation' in d['jobs']:
        names=['coordinator-result.json','calibration-result.json','continuation-result.json','amendment.json']+([f'origin{o}-result.json' for o in (218,219,220,221)] if d['coordinator']['status']=='completed' else [])
        fetch(names,'closing-meta');(MIRROR/'closing.json').write_text(json.dumps(d,indent=2)+'\n')
        print(json.dumps({'finished':True,'coordinator':d['coordinator'],'terminal_jobs':len(d['jobs']),'gpus':d['gpus']}),flush=True);break
    time.sleep(20)
else:raise TimeoutError('Read-only follower deadline')
