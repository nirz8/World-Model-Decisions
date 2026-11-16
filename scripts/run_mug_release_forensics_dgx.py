"""Two bounded, checkpointed diagnostic replays under the wmd tmux socket."""
import argparse,fcntl,json,os,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions');BASE=ROOT/'outputs/mug_release_forensics_2026-11-16';SOURCE=BASE/'source'
sys.path.insert(0,str(SOURCE/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch,write_once
p=argparse.ArgumentParser();p.add_argument('--detach',action='store_true');p.add_argument('--coordinator',action='store_true');p.add_argument('--origin',type=int,choices=(226,234));a=p.parse_args()
f=json.loads((BASE/'freeze.json').read_text());assert os.getuid()==1005
assert all(sha256_file(SOURCE/n)==h for n,h in f['source_sha256'].items())
assert all(sha256_file(Path(n))==h for n,h in f['reference_files'].items())
assert datetime.now(timezone.utc).isoformat()<f['no_new_jobs_after_utc'];assert not (BASE/'PAUSE').exists()
if a.detach:
 job,_=launch(ROOT/'outputs/jobs','mr06-coordinator-01',[sys.executable,str(Path(__file__).resolve()),'--coordinator'],900,ROOT,SOURCE/'scripts/run_job.py',detach=True)
 print(json.dumps({'job':str(job),'tmux_socket':'wmd','session':'wmd-mr06-coordinator-01'}));sys.exit(0)
if a.coordinator:
 for origin in (226,234):
  result=subprocess.call([sys.executable,str(Path(__file__).resolve()),'--origin',str(origin)])
  if result:raise RuntimeError('Diagnostic failed; preserve and stop, no retry')
 write_once(BASE/'coordinator-result.json',{'status':'completed','origins':[226,234],'model_calls':0});sys.exit(0)
assert a.origin is not None
lock=(ROOT/'tmp/gpu-1.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
before=subprocess.check_output(['nvidia-smi','-i','1','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip();uuid,used,util=[x.strip() for x in before.split(',')]
assert uuid not in json.loads((ROOT/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids'];assert int(used)<=512 and int(util)==0
assert uuid not in subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
name=f'mr06-e{a.origin}-mechanics';out=BASE/'artifacts'/name;out.mkdir(parents=True);work=ROOT/'tmp'/name;work.mkdir()
image=ROOT/'containers/sif/wmd-sim-f32f0febcb93.sif';assert sha256_file(image)==json.loads(image.with_suffix('.json').read_text())['sif_sha256']
ref=Path(f['cases'][str(a.origin)]['remote_reference']);cfg=Path(f['cases'][str(a.origin)]['remote_protocol']).parent
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--net','--network','none','--pwd','/workspace','--workdir',str(work),'--nv']
binds=[(SOURCE/'src','/workspace/src'),(SOURCE/'diagnostics/mug_release_forensics_2026-11-16','/workspace/diagnostic'),(SOURCE/'configs','/workspace/configs'),(ref,'/reference'),(cfg,'/calibration'),(BASE/'freeze.json','/freeze.json'),(ROOT/'data/robocasa/prepared/assets','/opt/robocasa/robocasa/models/assets'),(ROOT/'containers/source/robocasa-readonly/robocasa/models/objects/objects.py','/opt/robocasa/robocasa/models/objects/objects.py'),(ROOT/'containers/source/robosuite-lifecycle/robosuite/environments/base.py','/opt/robosuite/robosuite/environments/base.py')]
libs={Path(x.split('=>',1)[1].strip()).resolve() for x in subprocess.check_output(['/sbin/ldconfig','-p'],text=True).splitlines() if 'libnvidia-gpucomp.so' in x and '=>' in x};assert len(libs)==1;lib=libs.pop();vendor=Path('/usr/share/glvnd/egl_vendor.d/10_nvidia.json')
binds.extend([(lib,'/opt/wmd-nvidia/'+lib.name),(vendor,str(vendor))])
for orig,dest in binds:assert orig.exists();cmd+=['--bind',f'{orig}:{dest}:ro']
cmd+=['--bind',f'{out}:/outputs:rw']
env=['PYTHONPATH=/workspace/src:/opt/robocasa:/opt/robosuite','PYTHONDONTWRITEBYTECODE=1','OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2','MPLCONFIGDIR=/tmp/mpl','CUDA_VISIBLE_DEVICES=1','MUJOCO_EGL_DEVICE_ID=1','MUJOCO_GL=egl','PYOPENGL_PLATFORM=egl','LD_LIBRARY_PATH=/opt/wmd-nvidia:/.singularity.d/libs',f'__EGL_VENDOR_LIBRARY_FILENAMES={vendor}']
(out/'container.env').write_text('\n'.join(env)+'\n');cmd+=['--env-file',str(out/'container.env'),str(image),'python','-B','/workspace/diagnostic/worker.py','--origin',str(a.origin)]
write_once(out/'provenance.json',{'freeze_sha256':sha256_file(BASE/'freeze.json'),'gpu_before':before,'sif_sha256':sha256_file(image),'objects_patch_sha256':sha256_file(binds[7][0]),'lifecycle_patch_sha256':sha256_file(binds[8][0]),'gpu_library_sha256':sha256_file(lib)})
cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,cpus[:2]);os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
job,result=launch(ROOT/'outputs/jobs',name,cmd,240,ROOT,SOURCE/'scripts/run_job.py')
(out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','-i','1','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True));print(json.dumps(result));sys.exit(0 if result['state']=='succeeded' else 1)
