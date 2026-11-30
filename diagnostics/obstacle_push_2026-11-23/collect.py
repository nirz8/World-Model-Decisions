"""Retrieve this study's saved inputs, measurements and job receipts without overwriting prior artifacts."""
import io
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]/'outputs'/HERE.name
REMOTE='/raid/users_data/nsassy/World-Model-Decisions/outputs/'+HERE.name


def main():
    for batch in sys.argv[1:]:
        assert batch.isalnum()
        dest=ROOT/batch
        dest.mkdir(parents=True,exist_ok=True)
        files=['results','job.log','source.json','slots.json','worker.py','launch.py','measure.py','exitcode']
        cmd=shlex.join(['tar','-czf','-','-C',REMOTE+'/'+batch,*files])
        p=subprocess.run(['ssh','-o','ConnectTimeout=10','-o','BatchMode=yes','lab-dgx',cmd],stdout=subprocess.PIPE,check=True)
        with tarfile.open(fileobj=io.BytesIO(p.stdout)) as tar:
            for m in tar:
                path=Path(m.name)
                assert not path.is_absolute() and '..' not in path.parts
                if m.isdir(): continue
                assert m.isfile()
                out=dest/path
                out.parent.mkdir(exist_ok=True,parents=True)
                data=tar.extractfile(m).read()
                if out.exists(): assert out.read_bytes()==data
                else: out.write_bytes(data)
        print(batch,(dest/'exitcode').read_text().strip(),len(list(dest.glob('results/*/result.json'))))


if __name__=='__main__':
    main()
