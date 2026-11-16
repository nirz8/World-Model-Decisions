"""Resumable read-only mirroring; remote tmux owns all experiment execution."""
import json,shlex,subprocess,tarfile,time
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'outputs/mug_release_replication_2026-11-16';MIRROR=BASE/'mirror';MIRROR.mkdir(exist_ok=True);ARCH=BASE/'archives';ARCH.mkdir(exist_ok=True)
REMOTE='/raid/users_data/nsassy/World-Model-Decisions/outputs/mug_release_replication_2026-11-16';SSH=['ssh','-o','ControlPath=none','-o','ControlMaster=no','-o','BatchMode=yes','-o','ConnectTimeout=12','lab-dgx']
SCRIPT='''from pathlib import Path
import json,subprocess,hashlib
r=Path('/raid/users_data/nsassy/World-Model-Decisions');b=r/'outputs/mug_release_replication_2026-11-16';out={'slots':{},'jobs':{}}
for p in sorted((b/'artifacts').glob('*')) if (b/'artifacts').exists() else []:
 if (p/'episode.json').exists():
  d=json.loads((p/'episode.json').read_text());out['slots'][p.name]={k:d.get(k) for k in ('origin','stage','plan','repeat','status','success','prefix_available','held_precondition','actions_executed','seconds','error')}
 elif (p/'control-result.json').exists():
  d=json.loads((p/'control-result.json').read_text());out['slots'][p.name]={'stage':'control','status':d['status'],'pass':d['free_space_gate_pass'],'actions':d['actions']}
 elif (p/'model-result.json').exists():
  d=json.loads((p/'model-result.json').read_text());out['slots'][p.name]={'stage':'model','origin':int(p.name.split('-')[1][1:]),'status':d['status'],'queries':d['queries']}
 else:out['slots'][p.name]={'status':'running','commands':sum(1 for _ in (p/'steps.jsonl').open()) if (p/'steps.jsonl').exists() else 0}
for p in (b/'artifacts').glob('*'):
 if p.name in out['slots']:out['slots'][p.name]['closed_output']=(p/'gpu-after.txt').exists()
for p in (r/'outputs/jobs').glob('mr05-*'):
 if (p/'result.json').exists():out['jobs'][p.name]=json.loads((p/'result.json').read_text())
if (b/'checkpoint.json').exists():out['checkpoint']=json.loads((b/'checkpoint.json').read_text())
finished=sorted(b.glob('coordinator-*-result.json'))
if finished:
 p=finished[-1];out['coordinator']=json.loads(p.read_text());out['coordinator_file']=p.name
 out['gpus']=subprocess.check_output(['nvidia-smi','-i','1,2','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True)
 out['compute_apps']=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
 f=json.loads((b/'freeze.json').read_text())
 def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 out['source_hashes_pass']=all(sha(b/'source'/n)==h for n,h in f['source_sha256'].items())
 out['input_hashes_pass']=all(sha(b/'input'/n)==h for n,h in f['input_sha256'].items())
 pf=json.loads((b/'prefix-freeze.json').read_text()) if (b/'prefix-freeze.json').exists() else None
 out['prefix_hashes_pass']=all(sha(b/n)==h for n,h in pf['files'].items()) if pf else None
 out['closing_files']=[p.name for p in b.iterdir() if p.is_file() and p.name not in ('PAUSE',)]
print(json.dumps(out))
'''
def fetch(names,tag):
    path=ARCH/(tag+'.tar.gz');temporary=path.with_suffix('.part')
    with temporary.open('wb') as stream:subprocess.run(SSH+['tar -cz -C '+shlex.quote(REMOTE)+' '+' '.join(shlex.quote(x) for x in names)],stdout=stream,check=True,timeout=180)
    temporary.replace(path)
    with tarfile.open(path,'r:gz') as t:t.extractall(MIRROR,filter='data')
copied={p.name for p in (MIRROR/'artifacts').glob('*') if (p/'episode.json').exists()};last=None
end=datetime.fromisoformat(json.loads((BASE/'input/protocol.json').read_text())['hard_stop_utc']).timestamp()+60
while time.time()<end:
    response=subprocess.run(SSH+['python3 -c '+shlex.quote(SCRIPT)],capture_output=True,text=True,check=True,timeout=20);d=json.loads(response.stdout)
    tmp=BASE/'progress.json.tmp';tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.replace(BASE/'progress.json')
    done=[x for x in d['slots'].values() if x['status']=='completed'];prefix=[x for x in done if x['stage']=='prefix'];branches=[x for x in done if x['stage']=='branch'];primary=[x for x in branches if not x['repeat']]
    summary={'prefixes':len(prefix),'held':sum(x.get('held_precondition',{}).get('pass',False) for x in prefix),'primary_branches':len(primary),'native_successes':sum(x['success'] is True for x in primary),'replays':len(branches)-len(primary),'terminal_jobs':len(d['jobs']),'model_jobs':sum(x.get('stage')=='model' and x['status']=='completed' for x in d['slots'].values()),'model_queries':sum(x.get('queries',0) for x in d['slots'].values() if x.get('stage')=='model'),'control':next((x.get('pass') for x in d['slots'].values() if x.get('stage')=='control'),None)}
    if summary!=last:print(json.dumps(summary),flush=True);last=summary
    for name in d['slots']:
        if name not in copied and name in d['jobs'] and d['slots'][name].get('closed_output'):
            names=['artifacts/'+name]
            if name.endswith('-model'):names.append('exchange/'+name.split('-')[1])
            fetch(names,name);copied.add(name)
    if 'coordinator' in d:
        names=[n for n in d['closing_files'] if n.endswith('.json')];tag=d['coordinator_file'].removesuffix('.json')+'-meta';fetch(names,tag)
        (MIRROR/'closing.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({'finished':True,'coordinator':d['coordinator'],'gpus':d['gpus'],'terminal_jobs':len(d['jobs']),'model_jobs':sum(x.get('stage')=='model' and x['status']=='completed' for x in d['slots'].values()),'model_queries':sum(x.get('queries',0) for x in d['slots'].values() if x.get('stage')=='model'),'control':next((x.get('pass') for x in d['slots'].values() if x.get('stage')=='control'),None)}),flush=True);break
    time.sleep(20)
else:raise TimeoutError('Six-hour follower window ended; remote jobs keep their own bounded deadline')
