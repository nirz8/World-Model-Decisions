"""Run only the requested fixed simulator branches under the shared GPU lock."""
from pathlib import Path
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = Path('/raid/users_data/nsassy/World-Model-Decisions')
BASE = Path(__file__).resolve().parent
GPU = 1


def main():
    slots = json.loads((BASE / 'slots.json').read_text())
    assert all(sha == hashlib.sha256((BASE / name).read_bytes()).hexdigest()
               for name, sha in json.loads((BASE / 'source.json').read_text()).items())
    image = ROOT / 'containers/sif/wmd-sim-f32f0febcb93.sif'
    digest=subprocess.check_output(['sha256sum',str(image)],text=True).split()[0]
    assert digest == json.loads(image.with_suffix('.json').read_text())['sif_sha256']
    output = BASE / 'results'
    output.mkdir()
    work = BASE / 'work'
    work.mkdir()
    lib = next(Path(line.split('=>')[-1].strip()).resolve() for line in subprocess.check_output(['/sbin/ldconfig','-p'],text=True).splitlines() if 'libnvidia-gpucomp.so' in line)
    vendor = Path('/usr/share/glvnd/egl_vendor.d/10_nvidia.json')
    binds = [(ROOT/'outputs/future_accuracy_2026-11-22/source01/src','/workspace/src','ro'),
             (BASE,'/code','ro'),(output,'/outputs','rw'),
             (ROOT/'data/robocasa/prepared/assets','/opt/robocasa/robocasa/models/assets','ro'),
             (ROOT/'containers/source/robocasa-readonly/robocasa/models/objects/objects.py','/opt/robocasa/robocasa/models/objects/objects.py','ro'),
             (ROOT/'containers/source/robosuite-lifecycle/robosuite/environments/base.py','/opt/robosuite/robosuite/environments/base.py','ro'),
             (lib,'/opt/wmd-nvidia/'+lib.name,'ro'),(vendor,str(vendor),'ro')]
    env=BASE/'env'
    env.write_text('PYTHONPATH=/workspace/src:/opt/robocasa:/opt/robosuite:/code\nPYTHONDONTWRITEBYTECODE=1\nOMP_NUM_THREADS=2\nOPENBLAS_NUM_THREADS=2\nMKL_NUM_THREADS=2\nMPLCONFIGDIR=/tmp/mpl\nCUDA_VISIBLE_DEVICES=1\nMUJOCO_EGL_DEVICE_ID=1\nMUJOCO_GL=egl\nPYOPENGL_PLATFORM=egl\nLD_LIBRARY_PATH=/opt/wmd-nvidia:/.singularity.d/libs\n__EGL_VENDOR_LIBRARY_FILENAMES='+str(vendor)+'\n')
    call=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--net','--network','none','--pwd','/workspace','--workdir',str(work),'--nv']
    for src,dest,mode in binds:
        assert src.exists(), str(src)
        call.extend(['--bind',f'{src}:{dest}:{mode}'])
    call += ['--env-file',str(env),str(image),'python','-B','/code/worker.py']
    with (ROOT/'tmp/gpu-1.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for i in range(3):
            state=subprocess.check_output(['nvidia-smi','-i','1','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True)
            uuid,mem,util=map(str.strip,state.split(','))
            apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid','--format=csv,noheader'],text=True)
            assert uuid not in json.loads((ROOT/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids'] and uuid not in apps and int(mem)<=512 and int(util)==0
            if i<2: time.sleep(2)
        os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
        for seed,side,repeat in slots:
            name=f'{seed}-{side}-{repeat}'
            log=output/(name+'.log')
            with log.open('x') as f:
                subprocess.run(call+[str(seed),side,str(repeat)],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=240)
            print('completed',name,flush=True)
    (output/'finished.json').write_text(json.dumps(slots))


if __name__=='__main__':
    main()
