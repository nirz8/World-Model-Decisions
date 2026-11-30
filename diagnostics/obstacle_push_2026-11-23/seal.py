"""Retrieve only the initial calibration and early images, then commit the camera choices."""
import hashlib
import io
import json
from pathlib import Path
import shlex
import subprocess
import tarfile

from analyze import BASE, SIDES, measure

REMOTE='/raid/users_data/nsassy/World-Model-Decisions/outputs/obstacle_push_2026-11-23/pilot01/results'


def main():
    dest=BASE/'camera-only'
    names=[]
    for seed in range(4100,4108):
        names += [f'{seed}-left-0/calibration.json', f'{seed}-left-0/obs0.npz']
        names += [f'{seed}-{p}-0/obs32.npz' for p in SIDES]
    cmd=shlex.join(['tar','-czf','-','-C',REMOTE,*names])
    data=subprocess.run(['ssh','-o','ConnectTimeout=10','-o','BatchMode=yes','lab-dgx',cmd],
                        check=True,stdout=subprocess.PIPE).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as bundle:
        assert set(bundle.getnames())==set(names)
        for member in bundle:
            assert member.isfile()
            path=dest/member.name
            path.parent.mkdir(exist_ok=True,parents=True)
            raw=bundle.extractfile(member).read()
            if path.exists():
                assert raw==path.read_bytes()
            else:
                path.write_bytes(raw)
    choices={}
    for seed in range(4100,4108):
        paths={p:dest/f'{seed}-{p}-0' for p in SIDES}
        choices[seed]=dict(selectors=measure(paths))
    sealed=json.dumps(choices,sort_keys=True,allow_nan=False).encode()
    path=dest/'choices.json'
    if path.exists():
        assert path.read_bytes()==sealed
    else:
        path.write_bytes(sealed)
    print('Eight choices sealed',hashlib.sha256(sealed).hexdigest())


if __name__=='__main__':
    main()
