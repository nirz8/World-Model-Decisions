"""Snapshot and start one bounded, restart-independent batch on the DGX."""
import hashlib, io, json, shlex, subprocess, sys, tarfile
from pathlib import Path

here=Path(__file__).resolve().parent
host='lab-dgx'
root='/raid/users_data/nsassy/World-Model-Decisions/outputs/obstacle_push_2026-11-23'
batch=sys.argv[1]
assert batch.isalnum() and len(batch)<20
slots=[s.split(':') for s in sys.argv[2:]]
slots=[[int(seed),side,int(rep)] for seed,side,rep in slots]
assert all(s in [4096,4097,*range(4100,4108)] and p in ('left','right') and r in (0,1) for s,p,r in slots)
files={n:(here/n).read_bytes() for n in ('launch.py','worker.py','measure.py','analyze.py','protocol.md','freeze.json') if (here/n).exists()}
files['slots.json']=json.dumps(slots).encode()
files['source.json']=json.dumps({n:hashlib.sha256(v).hexdigest() for n,v in files.items()}).encode()
buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode='w:gz') as tar:
    for name,data in files.items():
        meta=tarfile.TarInfo(name);meta.size=len(data);tar.addfile(meta,io.BytesIO(data))
b=root+'/'+batch
setup="""import sys,tarfile,subprocess,pathlib,shlex
b=pathlib.Path(sys.argv[1]);b.mkdir(parents=True)
with tarfile.open(fileobj=sys.stdin.buffer,mode='r|gz') as t:
 for m in t:
  assert m.isfile() and m.name in ('worker.py','measure.py','launch.py','analyze.py','protocol.md','freeze.json','slots.json','source.json')
  (b/m.name).write_bytes(t.extractfile(m).read())
cmd='timeout 2700 python3 -u '+shlex.quote(str(b/'launch.py'))+' > '+shlex.quote(str(b/'job.log'))+' 2>&1; echo $? > '+shlex.quote(str(b/'exitcode'))
subprocess.run(['tmux','-L','wmd','new-session','-d','-s','wmd-push-'+b.name,cmd],check=True)
print(b)"""
subprocess.run(['ssh','-o','ConnectTimeout=10','-o','BatchMode=yes',host,shlex.join(['python3','-c',setup,b])],input=buf.getvalue(),check=True)
