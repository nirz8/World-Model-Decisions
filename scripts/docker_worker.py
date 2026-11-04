"""Bounded isolated Docker worker; cleanup targets only the container created here."""
import argparse,fcntl,json,os,re,subprocess,sys,time
from pathlib import Path
import signal
def interrupted(signum, _frame):
    raise KeyboardInterrupt(f'Signal {signum}; stop only this worker/builder')
signal.signal(signal.SIGTERM, interrupted)
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from wmd.gpu_guard import foreign_compute_pids
p=argparse.ArgumentParser();p.add_argument('--job-id',required=True);p.add_argument('--image',required=True);p.add_argument('--expected-image-id');p.add_argument('--timeout',type=int,default=120);p.add_argument('--gpu',type=int);p.add_argument('--profile',choices=['native','torch-reference'],default='native');p.add_argument('--input',type=Path);p.add_argument('--reference-source',type=Path);p.add_argument('--program',default='diagnostics/dgx_limits_2026-11-04/import_reference.py');a=p.parse_args()
assert re.fullmatch(r'[a-z0-9][a-z0-9-]{1,60}',a.job_id) and a.image.startswith('wmd-') and 1<=a.timeout<=900
program=(ROOT/a.program).resolve(strict=True);assert program.is_relative_to(ROOT/'diagnostics')
lock=None;gpu_before=None
if a.gpu is not None:
 assert ROOT==Path('/home/nirsassy/SAIL/World-Model-Decisions') and os.getuid()==1006 and a.gpu==0
 (ROOT/'tmp').mkdir(exist_ok=True);lock=(ROOT/'tmp/gpu-0.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 gpu_before=subprocess.check_output(['nvidia-smi','-i','0','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True,timeout=10).strip();uuid,mem,util=[s.strip() for s in gpu_before.split(',')]
 apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True,timeout=10)
 assert int(mem)<=512 and int(util)==0 and uuid not in apps,'GPU is not idle; no existing process may be stopped'
out=ROOT/'outputs/docker-workers'/a.job_id;out.mkdir(parents=True,exist_ok=False)
name='wmd-'+a.job_id;cmd=['docker','create','--name',name,'--label','wmd.owner=world-model-decisions','--network','none','--read-only','--tmpfs','/tmp:rw,size=2g','--cpus','2','--memory','16g' if a.gpu is not None else '4g','--shm-size','2g','--user',f'{os.getuid()}:{os.getgid()}','--security-opt','no-new-privileges','--workdir','/workspace']
for src,dst,mode in [(ROOT/'src','/workspace/src','ro'),(ROOT/'configs','/workspace/configs','ro'),(ROOT/'diagnostics','/workspace/diagnostics','ro'),(out,'/outputs','rw')]:cmd+=['--mount',f'type=bind,src={src},dst={dst}'+(",readonly" if mode=="ro" else "")]
if a.input:
 incoming=a.input.resolve(strict=True);assert incoming.is_relative_to(ROOT/'outputs') and {x.name for x in incoming.iterdir()}=={'manifest.json','observation.npz'}
 cmd+=['--mount',f'type=bind,src={incoming},dst=/inputs,readonly','--mount',f'type=bind,src={ROOT / "models"},dst=/models,readonly']
source='/opt/cosmos-policy'
if a.reference_source:
 ref=a.reference_source.resolve(strict=True);assert ref.is_relative_to(ROOT/'containers/source') and (ref/'wmd-patches.json').is_file() and a.profile=='torch-reference'
 cmd+=['--mount',f'type=bind,src={ref},dst=/opt/cosmos-policy-reference,readonly'];source='/opt/cosmos-policy-reference'
for e in ['MUJOCO_GL=disable','HOME=/tmp','USER=wmd','LOGNAME=wmd','TORCHINDUCTOR_CACHE_DIR=/tmp/torchinductor','OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','WANDB_MODE=disabled','MPLCONFIGDIR=/tmp/mpl','WMD_REFERENCE_DTYPE=bfloat16','WMD_EXECUTION_PROFILE='+a.profile,'WMD_COSMOS_SOURCE='+source,'PYTHONPATH=/workspace/src:'+source+':/opt/robocasa:/opt/robosuite']:
 cmd+=['--env',e]
if a.gpu is not None:cmd+=['--gpus','device=0','--env','CUDA_VISIBLE_DEVICES=0','--env','NVIDIA_DRIVER_CAPABILITIES=compute,utility']
resolved_image=json.loads(subprocess.check_output(['docker','image','inspect',a.image],text=True,timeout=10))[0]['Id']
if a.expected_image_id:assert resolved_image==a.expected_image_id,'Comparison image changed'
cmd+=[resolved_image,'python','-B','/workspace/'+a.program]
created=None;start=time.monotonic();report={'job_id':a.job_id,'image':a.image,'resolved_image_id':resolved_image,'profile':a.profile,'gpu_before':gpu_before,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip(),'timeout':a.timeout,'command':cmd}
try:
 created=subprocess.check_output(cmd,text=True,timeout=30).strip();assert re.fullmatch('[0-9a-f]{64}',created)
 with (out/'stdout.log').open('x') as stdout,(out/'stderr.log').open('x') as stderr:
  proc=subprocess.Popen(['docker','start','-a',created],stdout=stdout,stderr=stderr)
  until=time.monotonic()+a.timeout
  while proc.poll() is None:
   if time.monotonic()>=until:raise subprocess.TimeoutExpired(proc.args,a.timeout)
   if a.gpu is not None:
    try:
     # Inventory only: never send a signal to a PID discovered here.
     inv=json.loads(subprocess.check_output(['docker','inspect',created],text=True,timeout=10))[0]
     if inv['State']['Running']:
      top=subprocess.check_output(['docker','top',created,'-eo','pid'],text=True,timeout=10).splitlines()[1:]
      owned={int(x.strip()) for x in top if x.strip().isdigit()}
      apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True,timeout=10)
      foreign=foreign_compute_pids(apps,uuid,owned)
      if foreign:
       report['yielded_to_foreign_pids']=sorted(foreign)
       raise RuntimeError('Another GPU job appeared; yielding only our own container')
    except subprocess.CalledProcessError:
     # The container may exit between inspect and top; verify before classifying.
     if proc.poll() is None:
      state=json.loads(subprocess.check_output(['docker','inspect',created],text=True,timeout=10))[0]['State']
      if state['Running']:raise
      proc.wait(timeout=5)
   time.sleep(.5)
 report['exit_code']=proc.returncode;report['state']='succeeded' if proc.returncode==0 else 'failed'
except subprocess.TimeoutExpired:report['state']='timed_out'
except Exception as e:report.update(state='failed',error=repr(e));raise
finally:
 if created:
  # A returned immutable ID is the only cleanup target, never an enumerated container.
  inspect=json.loads(subprocess.check_output(['docker','inspect',created],text=True,timeout=10))[0]
  assert inspect['Config']['Labels']['wmd.owner']=='world-model-decisions'
  if inspect['State']['Running']:subprocess.run(['docker','stop','-t','2',created],check=True,timeout=15)
  if 'proc' in locals():
   try:proc.wait(timeout=5)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()
  report['container_image_id']=inspect['Image'];subprocess.run(['docker','rm',created],check=True,timeout=15,stdout=subprocess.DEVNULL);report['owned_container_removed']=True
 report['seconds']=time.monotonic()-start;(out/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='command'}))
raise SystemExit(0 if report['state']=='succeeded' else 1)
