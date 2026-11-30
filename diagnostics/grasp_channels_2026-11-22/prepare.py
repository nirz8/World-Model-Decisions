"""Freeze only the legal inputs required to replay the three saved grasps."""
from pathlib import Path
import hashlib
import json
import shutil
import tarfile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT / 'outputs/wrong_choice_2026-11-22'
OUT = ROOT / 'outputs/grasp_channels_2026-11-22'
INPUT = OUT / 'input'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    original_archive = OLD / 'finished.tgz'
    assert sha(original_archive) == 'eb280c346143563bf761ab4bd7f367947764d8355159959cc0ff324d31762c74'
    INPUT.mkdir(parents=True)
    for name in ('current', '195', '196', '197'):
        shutil.copytree(OLD / 'input' / name, INPUT / name)
    scores = json.loads((OLD / 'result/completed.json').read_text())
    anchors = {}
    with tarfile.open(original_archive) as archive:
        for plan in (195, 196, 197):
            for condition in ('native', 'bridge', 'actual'):
                reference = None
                for repeat in range(3):
                    tag = f'{plan}-joint-r{repeat}-{condition}'
                    path = OLD / 'result' / (tag + '.npz')
                    assert sha(path) == hashlib.sha256(archive.extractfile('result/' + path.name).read()).hexdigest()
                    with np.load(path, allow_pickle=False) as record:
                        latent = record['input']
                        if reference is None:
                            reference = latent
                            np.save(INPUT / f'{plan}-{condition}.npy', latent, allow_pickle=False)
                        np.testing.assert_array_equal(latent, reference)
                        if condition != 'native':
                            anchors[tag] = dict(output=hashlib.sha256(record['output'].tobytes()).hexdigest(),
                                                value=next(x['value'] for x in scores if x['tag']==tag))
    (INPUT / 'anchors.json').write_text(json.dumps(anchors, indent=2))
    for name in ('prepare.py', 'launch.py', 'worker.py', 'protocol.md'):
        shutil.copyfile(HERE/name, OUT/name)
    files = {str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}
    (OUT/'freeze.json').write_text(json.dumps(files, indent=2))
    with tarfile.open(OUT/'inputs.tgz', 'x:gz') as pack:
        for name in (*files, 'freeze.json'):
            pack.add(OUT/name, arcname=name, recursive=False)
    print(sha(OUT/'inputs.tgz'))


if __name__ == '__main__':
    main()
