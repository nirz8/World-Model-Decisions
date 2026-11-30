"""Freeze archived pixels, scorer replay inputs and prior-output checksums."""
import hashlib
import json
from pathlib import Path
import shutil
import tarfile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'outputs/grasp_views_2026-11-22'
OLD = ROOT / 'outputs/grasp_channels_2026-11-22'
GRASPS = ROOT / 'outputs/wrong_choice_2026-11-22'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    dest = BASE / 'input'
    dest.mkdir(parents=True)
    freeze = json.loads((OLD/'freeze.json').read_text())
    assert all(sha(OLD/name) == h for name, h in freeze.items())
    frozen_grasps = json.loads((GRASPS/'freeze.json').read_text())
    for directory in ('current','195','196','197'):
        shutil.copytree(OLD/'input'/directory, dest/directory)
    for plan in (195,196,197):
        for kind in ('actual','native'):
            name = f'{plan}-{kind}.npy'
            shutil.copyfile(OLD/'input'/name,dest/name)
        name = f'{plan}-actual.npz'
        p = GRASPS/'input'/name
        assert sha(p) == frozen_grasps['input/'+name]
        shutil.copyfile(p,dest/name)
    archive = OLD/'finished.tgz'
    assert sha(archive) == '5e1599b5a0ec1df00f3b6ae08916de749db177d094466c3ad9a54a5a48f91bd8'
    checks = {}
    with tarfile.open(archive) as tar:
        scores = json.load(tar.extractfile('result/completed.json'))
        for row in scores:
            if row['condition'] not in ('state_only','actual','exchange_camera'):
                continue
            name = row['tag']+'.npz'
            p = OLD/'result'/name
            assert sha(p) == hashlib.sha256(tar.extractfile('result/'+name).read()).hexdigest()
            with np.load(p) as z:
                checks[row['tag']] = dict(value=row['value'], output=hashlib.sha256(z['output'].tobytes()).hexdigest())
    assert len(checks)==24
    (dest/'checks.json').write_text(json.dumps(checks,indent=2))
    for name in ('launch.py','worker.py','prepare.py','protocol.md'):
        shutil.copyfile(HERE/name, BASE/name)
    # Use the exact context-replay and value-scoring helpers from the preceding run.
    shutil.copyfile(OLD/'worker.py',BASE/'previous_worker.py')
    files = {str(p.relative_to(BASE)):sha(p) for p in BASE.rglob('*') if p.is_file()}
    (BASE/'freeze.json').write_text(json.dumps(files,indent=2))
    with tarfile.open(BASE/'inputs.tgz','x:gz') as t:
        for name in (*files,'freeze.json'):
            t.add(BASE/name,arcname=name,recursive=False)
    print(sha(BASE/'inputs.tgz'))


if __name__ == '__main__':
    main()
