"""Package narrowly adapted versions of the archived simulator and frozen Cosmos worker."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'outputs'/HERE.name
OLD=ROOT/'outputs/same_side_push_2026-11-24/source'
COSMOS=HERE.with_name('cosmos_push_2026-11-24')
TEST=tuple(range(4600,4616))
PLANS=('tight','wide')
def digest(b):return hashlib.sha256(b).hexdigest()
def replace(source,old,new):
    assert source.count(old)==1,old
    return source.replace(old,new)
def write(path,b):
    if isinstance(b,str):b=b.encode()
    if path.exists():assert path.read_bytes()==b,path
    else:path.write_bytes(b)
def package():
    manifest=json.loads((OLD/'source.json').read_text())
    for k,v in manifest.items():assert digest((OLD/k).read_bytes())==v
    for phase in ('stage','rollouts'):
        dst=OUT/phase;dst.mkdir(exist_ok=True,parents=True)
        for name in ('worker.py','route.py','choice.py','launch.py','measure.py','tight_route.py','wide_route.py'):
            s=(OLD/name).read_text()
            if name=='route.py':s=replace(s,'range(4500, 4508)','range(4600, 4616)')
            if name=='worker.py' and phase=='stage':
                s=replace(s,'        commands=compile_commands(SIDE,', '''        if SIDE=='start':
            np.savez_compressed(OUT/'legal.npz',**{k:v for k,v in sim.observe().items() if k in
                (*[c+'_image' for c in CAMERAS],'robot0_eef_pos','robot0_eef_quat','robot0_gripper_qpos')})
            for plan in ('tight','wide'):
                proposed=compile_commands(plan,direction,center,local(pad()),controller.origin_ori.copy().T@frame)
                np.save(OUT/(plan+'.npy'),proposed[:32])
            return
        commands=compile_commands(SIDE,''')
            write(dst/name,s)
        slots=[[i,'start',0] for i in TEST] if phase=='stage' else [[i,p,0] for i in TEST for p in PLANS]
        write(dst/'slots.json',json.dumps(slots));files=sorted(p for p in dst.iterdir() if p.name in manifest and p.name!='source.json')
        write(dst/'source.json',json.dumps({p.name:digest(p.read_bytes()) for p in files},sort_keys=True))
    code=OUT/'code';code.mkdir(exist_ok=True)
    s=(COSMOS/'predict.py').read_text()
    s=replace(s,'(*range(4500+gpu-2,4508,2), 4400+gpu-2)','range(4600+gpu-2,4616,2)')
    s=replace(s,"        with np.load(inp/f'{origin}.npz') as z:obs=dict(z)",'''        import time
        until=time.monotonic()+1200
        while not (inp/f'{origin}.ready').is_file():
            if time.monotonic()>until:raise TimeoutError(f'Staged input missing for {origin}')
            time.sleep(3)
        with np.load(inp/f'{origin}.npz') as z:obs=dict(z)''')
    write(code/'predict.py',s)
    s=(COSMOS/'launch.py').read_text()
    s=replace(s,"base=root/'outputs/cosmos_push_2026-11-24'","base=root/'outputs/paired_push_prediction_2026-11-25'")
    s=replace(s,"base/'embed3':'/text'","root/'outputs/cosmos_push_2026-11-24/embed3':'/text'")
    s=replace(s,"f'cosmos-push-{mode}{gpu}'","f'paired-push-{mode}{gpu}'")
    write(code/'launch.py',s)
    for fname in ('coordinator.py','protocol.md'):write(code/fname,(HERE/fname).read_bytes())
if __name__=='__main__':package()
