"""Package legal saved inputs, prior control hashes and the offline worker."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import tarfile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'outputs' / HERE.name
OLD = ROOT / 'outputs/grasp_views_2026-11-22'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    for name, expected in json.loads((OLD / 'freeze.json').read_text()).items():
        assert sha(OLD / name) == expected
    archive = OLD / 'finished.tgz'
    assert sha(archive) == '8a198f9dd75924b6d80ac0735f2adcc54c462a08d7d2edcfe00de0893149eaf3'
    BASE.mkdir()
    dest = BASE / 'input'
    shutil.copytree(OLD / 'input', dest, ignore=shutil.ignore_patterns('checks.json'))
    checks = {}
    with tarfile.open(archive) as tar:
        for gpu in (2, 3):
            prefix = f'result-{gpu}/'
            rows = json.load(tar.extractfile(prefix + 'completed.json'))
            for row in rows:
                old = row['family'], row['mask']
                control = {('subset', 6): ('correct', 0), ('subset', 7): ('correct', 7),
                           ('exchange', 1): ('exchange', 7)}.get(old)
                if control is None:
                    continue
                def get_array(name, field):
                    with np.load(io.BytesIO(tar.extractfile(prefix + name).read())) as z:
                        return z[field]
                latent = get_array(row['input_file'], 'input')
                frame = get_array(row['tag'] + '.npz', 'value_frame')
                full = np.concatenate((latent[:, :, :10], frame[:, :, None]), axis=2)
                key = f"{control[0]}-{control[1]}-{row['plan']}-{row['seed']}"
                assert key not in checks
                checks[key] = dict(value=row['value'], output=hashlib.sha256(full.tobytes()).hexdigest())
    assert len(checks) == 24
    (dest / 'region_controls.json').write_text(json.dumps(checks, indent=2))
    for name in ('worker.py', 'prepare.py', 'protocol.md'):
        shutil.copyfile(HERE / name, BASE / name)
    shutil.copyfile(OLD / 'previous_worker.py', BASE / 'previous_worker.py')
    shutil.copyfile(OLD / 'worker.py', BASE / 'view_helpers.py')
    launch = (OLD / 'launch.py').read_text()
    old_bind = "(B/'previous_worker.py','/workspace/previous_worker.py')"
    assert launch.count(old_bind) == 1
    launch = launch.replace(old_bind, old_bind + ",(B/'view_helpers.py','/workspace/view_helpers.py')")
    launch = launch.replace(OLD.name, HERE.name).replace('wmd-grasp-views-01', 'wmd-wrist-regions-01')
    (BASE / 'launch.py').write_text(launch)
    files = {str(p.relative_to(BASE)): sha(p) for p in BASE.rglob('*') if p.is_file()}
    (BASE / 'freeze.json').write_text(json.dumps(files, indent=2))
    with tarfile.open(BASE / 'inputs.tgz', 'x:gz') as tar:
        for name in (*files, 'freeze.json'):
            tar.add(BASE / name, arcname=name, recursive=False)
    print(sha(BASE / 'inputs.tgz'))


if __name__ == '__main__':
    main()
