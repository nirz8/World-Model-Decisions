"""Assemble the fixed near-39 mm design and add read-only clearance measurements."""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT/"outputs/middle_lane_push_2026-11-25"
OUT = ROOT/"outputs"/HERE.name
STARTS = tuple(range(4800,4816))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def store(path, text):
    if path.exists():
        assert path.read_text() == text, path
    else:
        path.write_text(text)


def replace(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old,new)


def design(s):
    s = replace(s, "range(4700, 4708)", "range(4800, 4816)")
    first = s.index("    yaw_sign =")
    last = s.index("    return Scene",first)
    return s[:first]+"""    # Each cell is mirrored. Headings are measured toward the bypass side.
    angle_sign = 1 if stratum & 2 else -1
    separation = .0235 if stratum & 4 else .0165
    magnitude = 20 if stratum & 8 else 18
    lateral = sign * .039
    yaw = sign * angle_sign * np.deg2rad(magnitude)
    edge = True
"""+s[last:]


def instrument(s):
    s=replace(s,"import numpy as np","import numpy as np\nimport mujoco")
    s=replace(s,"        def geometry():","        gap_samples=[]; contact_samples=[]; corner_samples=[]\n        def geometry():")
    s=replace(s,"            xyz=geometry()", """            xyz=geometry()
            distance=mujoco.mj_geomDistance(m._model,d._data,box,post,.5,None)
            contact_dist=[c.dist for c in d.contact[:d.ncon] if {c.geom1,c.geom2}=={box,post}]
            gap_samples.append(float(distance))
            contact_samples.append(min(contact_dist) if contact_dist else np.nan)
            corner_samples.append(xyz.copy())""")
    s=replace(s,"        final=snapshot(96)", """        np.savez_compressed(OUT/'clearance.npz',surface_m=gap_samples,contact_m=contact_samples,
                            corners_local_m=np.array(corner_samples),post_local_m=local(d.geom_xpos[post]),
                            post_radius_m=m.geom_size[post,0])
        final=snapshot(96)""")
    return s


def package():
    for phase in ("stage","rollouts"):
        dst=OUT/phase
        dst.mkdir(exist_ok=True,parents=True)
        files=json.loads((SOURCE/phase/"source.json").read_text())
        for name,digest in files.items():
            path=SOURCE/phase/name
            assert sha(path)==digest
            s=path.read_text()
            if name=="slots.json":
                plans=("start",) if phase=="stage" else ("tight","wide")
                s=json.dumps([[i,p,0] for i in STARTS for p in plans])
            if name=="route.py":
                s=design(s)
            if name=="worker.py" and phase=="rollouts":
                s=instrument(s)
            store(dst/name,s)
        store(dst/"source.json",json.dumps({n:sha(dst/n) for n in files},sort_keys=True))
    dst=OUT/"code"
    dst.mkdir(exist_ok=True)
    for name in ("predict.py","launch.py","coordinator.py","run_outcomes.py"):
        s=(SOURCE/"code"/name).read_text()
        s=s.replace("4708","4816").replace("4701","4801").replace("4700","4800")
        s=s.replace(SOURCE.name,HERE.name).replace("middle-lane-push-","near39-push-")
        store(dst/name,s)
    store(dst/"protocol.md",(HERE/"protocol.md").read_text())


if __name__=="__main__":
    package()
