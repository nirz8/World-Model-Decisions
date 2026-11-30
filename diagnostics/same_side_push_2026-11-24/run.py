"""Package the archived simulator with the frozen pilot, submit it, and fetch blinded inputs."""
import hashlib
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = HERE.with_name('steered_push_2026-11-23')
ARCHIVE = ROOT/'outputs'/PREVIOUS.name
LOCAL = ROOT/'outputs'/HERE.name
BATCH = 'pilot01'
REMOTE = '/raid/users_data/nsassy/World-Model-Decisions/outputs/'+HERE.name
SEEDS = range(4500,4508)
PLANS = ('tight','wide')


def original(batch, name):
    src = ARCHIVE/batch/name
    checks = json.loads((src.parent/'source.json').read_bytes())
    data = src.read_bytes()
    assert hashlib.sha256(data).hexdigest() == checks[name]
    return data


def package():
    worker = original('mirrorC','worker.py').decode()
    start = worker.index('        commands=compile_commands(')
    end = worker.index('        if REP:', start)
    worker = worker[:start]+'''        from route import before_action, scene
        direction=scene(SEED).bypass
        commands=compile_commands(SIDE,direction,center,local(pad()),controller.origin_ori.copy().T@frame)
        decision=before_action(initial['found'],direction)
        (OUT/'before_action.json').write_text(json.dumps(decision,allow_nan=False))
'''+worker[end:]
    compile(worker, 'worker.py', 'exec')
    files = {f:original('mirrorC',f) for f in ('launch.py','measure.py')}
    files['choice.py'] = (PREVIOUS/'choice.py').read_bytes()
    assert hashlib.sha256(files['choice.py']).hexdigest() == json.loads((ARCHIVE/'fresh01/source.json').read_bytes())['choice.py']
    files.update({'worker.py':worker.encode(),'tight_route.py':original('mirrorB','route.py'),
                  'wide_route.py':original('mirrorC','route.py')})
    files.update({f:(HERE/f).read_bytes() for f in ('route.py','protocol.md')})
    slots = [[i,p,0] for i in SEEDS for p in PLANS]+[[i,p,1] for i in (4500,4507) for p in PLANS]
    files['slots.json'] = json.dumps(slots).encode()
    files['source.json'] = json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in files.items()},sort_keys=True).encode()
    return files


def stage():
    path = LOCAL/'source'
    path.mkdir(exist_ok=True,parents=True)
    for k,v in package().items():
        output=path/k
        if output.exists():assert output.read_bytes()==v,k
        else:output.write_bytes(v)
    return path


def submit():
    files=package()
    for k,v in files.items():
        assert (LOCAL/'source'/k).read_bytes()==v
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w:gz') as t:
        for k,v in files.items():
            m=tarfile.TarInfo(k)
            m.size=len(v)
            t.addfile(m,io.BytesIO(v))
    remote_script="""import pathlib,sys,shlex,tarfile,subprocess,json
dst=pathlib.Path(sys.argv[1]);dst.mkdir(parents=True)
allowed=set(json.loads(sys.argv[2]))
with tarfile.open(fileobj=sys.stdin.buffer,mode='r|gz') as tar:
 for m in tar:
  assert m.isfile() and m.name in allowed
  allowed.remove(m.name);(dst/m.name).write_bytes(tar.extractfile(m).read())
assert not allowed
job='timeout 2700 python3 -u '+shlex.quote(str(dst/'launch.py'))+' > '+shlex.quote(str(dst/'job.log'))+' 2>&1; echo $? > '+shlex.quote(str(dst/'exitcode'))
subprocess.run(['tmux','-L','wmd','new-session','-d','-s','wmd-same-side-pilot01',job],check=True)
print(dst)"""
    cmd=shlex.join(['python3','-c',remote_script,REMOTE+'/'+BATCH,json.dumps(list(files))])
    subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx',cmd],input=buf.getvalue(),check=True)


def fetch(mode):
    # Reuse the old pilot's write-once transport. Only named early files can be opened before the seal.
    import importlib.util
    spec=importlib.util.spec_from_file_location('previous_transport',PREVIOUS/'run.py')
    transport=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(transport)
    transport.LOCAL,transport.REMOTE=LOCAL,REMOTE
    if mode=='early':
        names=[f'results/{i}-{p}-0/{f}' for i in SEEDS for p in PLANS
               for f in ('calibration.json','obs0.npz','obs32.npz','before_action.json')]
    else:
        assert (LOCAL/'sealed-choices.json').is_file()
        names=['results','slots.json','source.json','exitcode','job.log']
    transport.fetch(BATCH,names)


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='stage':stage()
    elif mode=='run':submit()
    elif mode in ('early','outcomes'):fetch(mode)
    else:raise ValueError(mode)
