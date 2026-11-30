"""Reuse the audited simulator and model jobs, changing only start geometry and scheduling."""
import json
from pathlib import Path
import hashlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT/"outputs/near39_push_2026-11-25"
OUT=ROOT/"outputs"/HERE.name
STARTS=tuple(range(4900,4916))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,s):
    if path.exists():
        assert path.read_text()==s,path
    else:
        path.write_text(s)


def design(s):
    s=s.replace("range(4800, 4816)","range(4900, 4916)")
    a=s.index("    # Each cell")
    b=s.index("    return Scene",a)
    return s[:a]+"""    rng = np.random.default_rng(312900 + stratum//2)
    offset = rng.uniform(.0393,.0407) if stratum & 8 else rng.uniform(.0381,.0390)
    separation = rng.uniform(.0222,.0255) if stratum & 4 else rng.uniform(.0155,.0180)
    angle_sign = 1 if stratum & 2 else -1
    lateral = sign * offset
    yaw = sign * angle_sign * np.deg2rad(rng.uniform(17,22))
    edge = True
"""+s[b:]


def package():
    for phase in ("stage","batch1","batch2"):
        stage=phase=="stage"
        src=OLD/("stage" if stage else "rollouts")
        dst=OUT/phase
        dst.mkdir(parents=True,exist_ok=True)
        manifest=json.loads((src/"source.json").read_text())
        for name,h in manifest.items():
            assert sha(src/name)==h
            s=(src/name).read_text()
            if name=="route.py":
                s=design(s)
            if name=="slots.json":
                ids=STARTS if stage else [i for i in STARTS if (i-4900)//2%2==int(phase[-1])-1]
                s=json.dumps([[i,p,0] for i in ids for p in (("start",) if stage else ("tight","wide"))])
            if name=="launch.py" and phase=="batch2":
                for a,b in [("GPU = 1","GPU = 2"),("CUDA_VISIBLE_DEVICES=1","CUDA_VISIBLE_DEVICES=2"),("MUJOCO_EGL_DEVICE_ID=1","MUJOCO_EGL_DEVICE_ID=2"),("gpu-1.lock","gpu-2.lock"),("'-i','1'","'-i','2'")]:
                    assert s.count(a)==1
                    s=s.replace(a,b)
            write(dst/name,s)
        write(dst/"source.json",json.dumps({n:sha(dst/n) for n in manifest},sort_keys=True))
    dst=OUT/"code";dst.mkdir(exist_ok=True)
    for name in ("predict.py","launch.py","coordinator.py"):
        s=(OLD/"code"/name).read_text().replace("4816","4916").replace("4801","4901").replace("4800","4900")
        write(dst/name,s.replace(OLD.name,HERE.name).replace("near39-push-","side-contact-push-"))
    write(dst/"run_outcomes.py",(HERE/"run_outcomes.py").read_text())
    write(dst/"protocol.md",(HERE/"protocol.md").read_text())


if __name__=="__main__":
    package()
