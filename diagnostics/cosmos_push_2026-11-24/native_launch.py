"""Reuse the primary worker's recorded, isolated environment for the native-task check."""
import fcntl,json,subprocess,sys,time
from pathlib import Path
root=Path('/raid/users_data/nsassy/World-Model-Decisions');base=root/'outputs/cosmos_push_2026-11-24'
gpu=int(sys.argv[1]);assert gpu in (2,3)
prev=base/f'predict{gpu}';assert (prev/'status.txt').read_text().strip()=='0'
receipt=json.loads((prev/'launch.json').read_text());binds=receipt['binds']
binds={k:v for k,v in binds.items() if v not in ('/inputs','/text')};binds[str(base/'native-input')]='/inputs'
out=base/f'native{gpu}';out.mkdir(exist_ok=True)
lock=(root/'tmp'/f'gpu-{gpu}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
for i in range(3):
    state=subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
    uid,mem,util=state.split(', ');assert uid not in json.loads((root/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
    assert int(mem)<=512 and int(util)==0 and uid not in subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid','--format=csv,noheader'],text=True)
    if i<2:time.sleep(3)
work=root/'tmp'/f'push-native-matched{gpu}';work.mkdir(exist_ok=True)
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--net','--network','none','--nv','--pwd','/workspace','--workdir',str(work)]
for k,v in binds.items():cmd+=['--bind',f'{k}:{v}:ro']
cmd+=['--bind',f'{out}:/out:rw']
for e in ['PYTHONPATH=/workspace/src:/opt/cosmos-policy:/opt/robocasa:/opt/robosuite:/code','WMD_REFERENCE_DTYPE=bfloat16','OMP_NUM_THREADS=2','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1',f'CUDA_VISIBLE_DEVICES={gpu}']:
    cmd+=['--env',e]
cmd+=[str(root/'containers/sif/pytorch-2.7.0-cu126.sif'),'/opt/wmd-python/bin/python','-Bu','/code/native_matched.py',str(gpu)]
(out/'launch.json').write_text(json.dumps(dict(binds=binds,gpu=state),indent=2))
proc=subprocess.run(cmd,cwd=root,timeout=1100);(out/'status.txt').write_text(str(proc.returncode)+'\n');sys.exit(proc.returncode)
