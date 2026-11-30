"""Package common-prefix probe and branch workers from the audited simulation."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/"outputs"/HERE.name
OLD=ROOT/"outputs/horizon_replication_2026-11-26"
DEV=tuple(range(4900,4916))
TEST=tuple(range(5000,5032))
ALL=DEV+TEST
PLANS=("tight","wide")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(path,data):
    if path.exists():
        assert path.read_text()==data,path
    else:
        with path.open("x") as f:
            f.write(data)


def repl(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)


def shared_commands(original,wide):
    import numpy as np
    branched=original.copy()
    branched[:16]=wide[:16]
    branched[16:26,:3]+=(original[:16,:3]-wide[:16,:3]).sum(axis=0)/10
    np.testing.assert_allclose(branched[:26].sum(axis=0),original[:26].sum(axis=0),atol=1e-12,rtol=0)
    assert np.max(abs(branched[:,:3]))<=.80
    return branched


def pack():
    import inspect
    for phase in ("prepare1","prepare4","trial1","trial4"):
        gpu=int(phase[-1])
        src=OLD/"batch1"
        dst=OUT/phase
        dst.mkdir(parents=True,exist_ok=True)
        manifest=json.loads((src/"source.json").read_text())
        for n,h in manifest.items():
            assert sha(src/n)==h
            s=(src/n).read_text()
            if n=="route.py":
                s=repl(s,"STARTS = tuple(range(5000, 5032))","STARTS = tuple(range(4900,4916))+tuple(range(5000,5032))")
                s=repl(s,"stratum = seed - STARTS[0]","stratum = seed - (4900 if seed<5000 else 5000)")
                s=repl(s,"620011 + stratum//2","(312900 if seed<5000 else 620011) + stratum//2")
            if n=="worker.py":
                s=repl(s,"def fmt(values):",inspect.getsource(shared_commands)+"\ndef fmt(values):")
                s=repl(s,"            print('VIEW',t,",'''            if t in (0,16):
                np.savez_compressed(OUT/f"legal{t}.npz",**{k:v for k,v in obs.items() if k in
                    (*[c+"_image" for c in CAMERAS],"robot0_eef_pos","robot0_eef_quat","robot0_gripper_qpos")})
            print('VIEW',t,''')
                s=repl(s,"        commands=compile_commands(SIDE,direction,center,local(pad()),controller.origin_ori.copy().T@frame)",'''        args=(direction,center,local(pad()),controller.origin_ori.copy().T@frame)
        wide=compile_commands("wide",*args)
        tight=shared_commands(compile_commands("tight",*args),wide)
        np.save(OUT/"plan-wide.npy",wide)
        np.save(OUT/"plan-tight.npy",tight)
        for plan,seq in (("wide",wide),("tight",tight)):
            for t0 in (0,16):
                np.save(OUT/f"{plan}-{t0}.npy",seq[t0:t0+32])
        commands=tight if SIDE=="tight" else wide''')
                s=repl(s,"            if t==32: endpoint=snapshot(t)",'''            if t in (12,14,16):
                snap=snapshot(t)
                if t==16:
                    (OUT/"prefix.json").write_text(json.dumps(dict(trace=trace[:],snapshot=snap)))
                    (OUT/"ready").write_text("complete")
                    if SIDE=="probe":
                        return
            if t==32: endpoint=snapshot(t)''')
            if n=="launch.py" and gpu!=1:
                for a,b in [("GPU = 1","GPU = 4"),("CUDA_VISIBLE_DEVICES=1","CUDA_VISIBLE_DEVICES=4"),
                            ("MUJOCO_EGL_DEVICE_ID=1","MUJOCO_EGL_DEVICE_ID=4"),("gpu-1.lock","gpu-4.lock"),
                            ("'-i','1'","'-i','4'")]:
                    s=repl(s,a,b)
            if n=="slots.json":
                ids=[i for i in ALL if i%2==int(gpu==4)]
                if phase.startswith("prepare"):
                    slots=[[i,"tight" if i in DEV else "probe",0] for i in ids]
                    slots += [[i,"wide",0] for i in ids if i in (4900,4915)]
                else:
                    slots=[[i,"tight",0] for i in ids if i in TEST]
                    slots += [[i,"wide",0] for i in ids if i in (5003,5019)]
                s=json.dumps(slots)
            write(dst/n,s)
        write(dst/"source.json",json.dumps({n:sha(dst/n) for n in manifest},sort_keys=True))
    dst=OUT/"code"
    dst.mkdir(exist_ok=True)
    s=(OLD/"code/predict.py").read_text()
    s=repl(s,"for origin in range(5000+gpu-2,5032,2):",
           "for origin in [i+offset for i in (*range(4900+gpu-2,4916,2),*range(5000+gpu-2,5032,2)) for offset in (0,10000)]:")
    s=repl(s,"(('tight','wide') if origin>=4500 else ('left','right'))","(('tight','wide') if origin>=10000 else ('tight',))")
    write(dst/"predict.py",s)
    write(dst/"launch.py",(OLD/"code/launch.py").read_text().replace(OLD.name,HERE.name).replace("horizon-repl-","contact-obs-"))
    write(dst/"coordinate_dgx.py",(HERE/"coordinate_dgx.py").read_text())
    write(dst/"protocol.md",(HERE/"protocol.md").read_text())
    write(OUT/"manifest.json",json.dumps({str(p.relative_to(OUT)):sha(p) for p in
          [*(dst.glob("*")),*(OUT.glob("*/source.json"))]},sort_keys=True,indent=2))


if __name__=="__main__":
    pack()
