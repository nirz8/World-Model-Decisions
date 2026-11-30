"""Prepare the archived DGX workers with new, prespecified scene draws."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "outputs" / HERE.name
PREVIOUS = ROOT / "outputs/side_contact_push_2026-11-25"
SHIFT = HERE.with_name("shifted_finish_2026-11-26")
SIDE = HERE.with_name(PREVIOUS.name)
LEGACY = HERE.with_name("paired_push_prediction_2026-11-25")
STARTS = tuple(range(5000,5032))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, content):
    if path.exists():
        assert path.read_text() == content, path
    else:
        with path.open("x") as f:
            f.write(content)


def replace(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old,new)


def package():
    for phase in ("stage","batch1","batch2"):
        src = PREVIOUS / phase
        dst = OUT / phase
        dst.mkdir(parents=True,exist_ok=True)
        manifest = json.loads((src/"source.json").read_text())
        for name,h in manifest.items():
            assert digest(src/name) == h
            content = (src/name).read_text()
            if name == "route.py":
                content = replace(content,"4900, 4916","5000, 5032")
                content = replace(content,"312900 + stratum//2","620011 + stratum//2")
                content = replace(content,"if stratum & 8 else","if stratum >= 16 or stratum & 8 else")
                content = replace(content,"if stratum & 2 else","if stratum >= 16 or stratum & 2 else")
            if name == "slots.json":
                ids = STARTS if phase == "stage" else [i for i in STARTS if (i-5000)//2%2 == int(phase[-1])-1]
                content = json.dumps([[i,p,0] for i in ids for p in (("start",) if phase=="stage" else ("tight","wide"))])
            write(dst/name,content)
        write(dst/"source.json",json.dumps({name:digest(dst/name) for name in manifest},sort_keys=True))
    code = OUT / "code"
    code.mkdir(exist_ok=True)
    for name in ("predict.py","launch.py","coordinator.py"):
        content = (PREVIOUS/"code"/name).read_text()
        content = content.replace(PREVIOUS.name,HERE.name).replace("side-contact-push-","horizon-repl-")
        content = content.replace("4916","5032").replace("4901","5001").replace("4900","5000")
        write(code/name,content)
    gate = (PREVIOUS/"code/run_outcomes.py").read_text().replace("4900,4916","5000,5032")
    gate = replace(gate, '        for name,h in e["inputs"].items():', '''        for g in ("inner","outer"):
            choices=e["shifted"]["goals"][g]["choices"]
            assert all(choices[m] in ("tight","wide") for m in ("side","side_tail","symmetric","side_command_tail","direct_components","direct_margin","goal_lookup"))
        for name,h in e["inputs"].items():''')
    write(code/"run_outcomes.py",gate)
    write(code/"protocol.md",(HERE/"protocol.md").read_text())
    # Bind prior thresholds and all training outputs before the new starts are staged.
    fixed = [HERE/"protocol.md", HERE/"package_run.py", SHIFT/"development.json", SHIFT/"study.py",
             SHIFT/"development.py", SIDE/"weights.json", SIDE/"model.py", LEGACY/"model.json",
             LEGACY/"forecast.py", LEGACY/"evaluate.py", HERE.with_name("near39_push_2026-11-25")/"measurement.py",
             HERE.with_name("cosmos_push_2026-11-24")/"box_reader.py"]
    fixed += [ROOT/"outputs/same_side_push_2026-11-24/source"/n for n in
              ("choice.py","route.py","tight_route.py","wide_route.py","measure.py")]
    fixed += list(code.glob("*.py"))+[OUT/p/"source.json" for p in ("stage","batch1","batch2")]
    write(OUT/"frozen.json",json.dumps({str(p.relative_to(ROOT)):digest(p) for p in fixed},indent=2))


if __name__ == "__main__":
    package()
