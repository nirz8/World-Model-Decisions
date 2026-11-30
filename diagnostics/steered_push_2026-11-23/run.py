"""Use the original pilot's simulator, contact monitor, exact replays and isolated DGX launcher."""
import hashlib
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('obstacle_push_2026-11-23')
REMOTE='/raid/users_data/nsassy/World-Model-Decisions/outputs/'+HERE.name
LOCAL=HERE.parents[1]/'outputs'/HERE.name
SIDES=('left','right')


def put(tar,name,data):
    member=tarfile.TarInfo(name)
    member.size=len(data)
    tar.addfile(member,io.BytesIO(data))


def provision(batch,slots):
    files={n:(OLD/n).read_bytes() for n in ('launch.py','measure.py')}
    patch=(HERE/'worker.patch').read_bytes()
    worker=subprocess.run(['patch','--quiet','--output=-',str(OLD/'worker.py')],input=patch,stdout=subprocess.PIPE,check=True)
    files['worker.py']=worker.stdout
    for name in ('route.py','protocol.md','choice.py','calibrated.json'):
        if (HERE/name).is_file():
            files[name]=(HERE/name).read_bytes()
    files['slots.json']=json.dumps(slots).encode()
    files['source.json']=json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in files.items()}).encode()
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w:gz') as tar:
        for name,data in files.items():
            put(tar,name,data)
    path=REMOTE+'/'+batch
    program="""import pathlib,sys,subprocess,shlex,tarfile
dest=pathlib.Path(sys.argv[1]);dest.mkdir(parents=True)
with tarfile.open(fileobj=sys.stdin.buffer,mode='r|gz') as tar:
 for m in tar:
  assert m.isfile() and m.name in ('launch.py','measure.py','worker.py','source.json','slots.json','route.py','protocol.md','choice.py','calibrated.json')
  (dest/m.name).write_bytes(tar.extractfile(m).read())
cmd='timeout 2700 python3 -u '+shlex.quote(str(dest/'launch.py'))+' > '+shlex.quote(str(dest/'job.log'))+' 2>&1; echo $? > '+shlex.quote(str(dest/'exitcode'))
subprocess.run(['tmux','-L','wmd','new-session','-d','-s','wmd-steer-'+dest.name,cmd],check=True)
print(dest)"""
    subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx',shlex.join(['python3','-c',program,path])],
                   input=buf.getvalue(),check=True)


def fetch(batch,names):
    cmd=shlex.join(['tar','-czf','-','-C',REMOTE+'/'+batch,*names])
    data=subprocess.run(['ssh','-o','ConnectTimeout=10','-o','BatchMode=yes','lab-dgx',cmd],check=True,stdout=subprocess.PIPE).stdout
    dest=LOCAL/batch
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for m in tar:
            if m.isdir():continue
            p=Path(m.name)
            assert not p.is_absolute() and '..' not in p.parts and m.isfile()
            path=dest/p;path.parent.mkdir(exist_ok=True,parents=True)
            raw=tar.extractfile(m).read()
            if path.exists():assert path.read_bytes()==raw
            else:path.write_bytes(raw)


def main():
    op,batch=sys.argv[1:]
    assert batch.isalnum() and len(batch)<20
    commission = batch.startswith('mirror')
    seeds=(4400,4401) if commission else range(4410,4418)
    slots=[[i,s,0] for i in seeds for s in SIDES]
    if not commission:slots += [[i,s,1] for i in (4410,4417) for s in SIDES]
    if op=='run':
        provision(batch,slots)
    elif op=='inputs':
        fetch(batch,[f'results/{i}-{s}-0/{file}' for i in seeds for s in SIDES for file in ('calibration.json','obs0.npz','commands.npy','before_action.json')])
    elif op=='early':
        fetch(batch,[f'results/{i}-{s}-0/obs32.npz' for i in seeds for s in SIDES])
    elif op=='get':
        fetch(batch,['results','source.json','slots.json','worker.py','launch.py','measure.py','route.py','protocol.md','exitcode','job.log'])
    else:
        raise ValueError(op)

if __name__=='__main__':main()
