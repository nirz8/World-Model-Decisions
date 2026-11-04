"""Verify the minimal observation/candidate exchange on lab-5090 without GPU use."""
from pathlib import Path
import base64,hashlib,json,shlex,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from wmd.observation_bundle import read_bundle
from wmd.candidate_bundle import read_candidate
root=ROOT/'outputs/dgx_limits_2026-11-04'
obs=root/'dgx-kitchen-cleanup-01/legal-model-input';cand=root/'dgx-model-joint-bf16-02/candidate-bundle'
_,m=read_bundle(obs);read_candidate(cand,m['digest'])
files={}
for kind,directory in [('observation',obs),('candidate',cand)]:
 for p in directory.iterdir():
  raw=p.read_bytes();files[kind+'/'+p.name]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'base64':base64.b64encode(raw).decode()}
payload=json.dumps(files).encode()
remote='''import base64,hashlib,json,os,pathlib,sys
assert os.getuid()==1006
root=pathlib.Path('/home/nirsassy/SAIL/World-Model-Decisions/outputs/transfers/dgx-minimal-20261104-01')
files=json.load(sys.stdin)
assert set(files)=={'observation/manifest.json','observation/observation.npz','candidate/manifest.json','candidate/candidate.npz'}
assert sum(x['bytes'] for x in files.values())<1000000
root.mkdir(parents=True,exist_ok=False)
receipt={}
for name,item in files.items():
 raw=base64.b64decode(item['base64'],validate=True)
 assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
 p=root/name;p.parent.mkdir(exist_ok=True)
 with p.open('xb') as f:f.write(raw)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
 receipt[name]={'sha256':item['sha256'],'bytes':len(raw)}
print(json.dumps({'destination':str(root),'files':receipt,'gpu_used':False}))
'''
t=time.monotonic();p=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8','lab-5090',shlex.join(['python3','-c',remote])],input=payload,capture_output=True,check=True,timeout=30)
report=json.loads(p.stdout);report.update(seconds_including_ssh=time.monotonic()-t,payload_bytes=sum(x['bytes'] for x in files.values()),transport_json_bytes=len(payload),note='CPU transfer integrity only; native model parity not executed')
with (root/'transfer-receipt.json').open('x') as f:json.dump(report,f,indent=2)
print(json.dumps(report))
