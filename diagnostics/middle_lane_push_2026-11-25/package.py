"""Package the previous audited pipeline with the middle-lane start distribution."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/"outputs"/HERE.name
PREVIOUS=HERE.with_name("paired_push_prediction_2026-11-25")
SOURCE=ROOT/"outputs"/PREVIOUS.name
TEST=range(4700,4708)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def store(path,text):
    if path.exists():
        assert path.read_text()==text,path
    else:
        path.write_text(text)


def change(source,original,replacement):
    assert original in source,original
    return source.replace(original,replacement)


def package():
    for phase in ("stage","rollouts"):
        dst=OUT/phase
        dst.mkdir(exist_ok=True,parents=True)
        manifest=json.loads((SOURCE/phase/"source.json").read_text())
        for name,expected in manifest.items():
            path=SOURCE/phase/name
            assert sha(path)==expected
            if name=="slots.json":
                continue
            s=path.read_text()
            if name=="route.py":
                s=change(s,"range(4600, 4616)","range(4700, 4708)")
                s=change(s,"edge = bool(stratum & 4)","edge = False")
                s=change(s,"(rng.uniform(.038, .052) if edge else rng.uniform(0, .004))","rng.uniform(.028, .031)")
            store(dst/name,s)
        slots=[[i,p,0] for i in TEST for p in (("start",) if phase=="stage" else ("tight","wide"))]
        store(dst/"slots.json",json.dumps(slots))
        store(dst/"source.json",json.dumps({n:sha(dst/n) for n in manifest},sort_keys=True))
    code=OUT/"code"
    code.mkdir(exist_ok=True)
    predictor=change((SOURCE/"code/predict.py").read_text(),"4600+gpu-2,4616","4700+gpu-2,4708")
    launcher=change((SOURCE/"code/launch.py").read_text(),PREVIOUS.name,HERE.name)
    launcher=change(launcher,"paired-push-","middle-lane-push-")
    coordinator=(PREVIOUS/"coordinator.py").read_text().replace("4600","4700").replace("4601","4701").replace("4616","4708")
    runner=change((PREVIOUS/"run_outcomes.py").read_text(),"4600,4616","4700,4708")
    for name,source in [("predict.py",predictor),("launch.py",launcher),("coordinator.py",coordinator),
                        ("run_outcomes.py",runner),("protocol.md",(HERE/"protocol.md").read_text())]:
        store(code/name,source)

if __name__=="__main__":
    package()
