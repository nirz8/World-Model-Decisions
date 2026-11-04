"""One bounded comparison sequence; wait for idle5090, never stop other work."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--wait-seconds',type=int,default=3600);p.add_argument('--build-id',default='wmd-native-parity-20261104-retry01');a=p.parse_args()
assert ROOT==Path('/home/nirsassy/SAIL/World-Model-Decisions') and os.getuid()==1006 and 30<=a.wait_seconds<=21600
import re
assert re.fullmatch(r'wmd-[a-z0-9-]{1,55}',a.build_id)
build_path=ROOT/'outputs/builds'/a.build_id/'result.json'
build_deadline=time.monotonic()+2100
while not build_path.exists():
 if time.monotonic()>=build_deadline:raise TimeoutError('Native image did not finish within the preparation window')
 time.sleep(30)
build=json.loads(build_path.read_text());assert build['state']=='succeeded' and build['builder_stopped']
image='wmd-model:native-cu128';actual=json.loads(subprocess.check_output(['docker','image','inspect',image],text=True,timeout=10))[0]['Id'];assert actual==build['image']
incoming=ROOT/'outputs/transfers/dgx-minimal-20261104-01/observation';ref=ROOT/'containers/source/cosmos-policy-reference-v3';assert incoming.is_dir() and (ref/'wmd-patches.json').is_file()
steps=[('parity-operators-01','native','native_operator_parity.py',False),('parity-native-bank-01','native','model_bank_probe.py',True),('parity-reference-bank-01','torch-reference','model_bank_probe.py',True)]
cpu_job='native-cpu-import-02'
for name in [cpu_job, *(x[0] for x in steps)]:assert not (ROOT/'outputs/docker-workers'/name).exists(),'Do not repeat completed/failed comparisons automatically'
report={'scope':'one predeclared comparison; no training, rollout or process interference','image_id':actual,'stages':[]}
output=ROOT/'outputs/parity-window-20261104.json';assert not output.exists();deadline=time.monotonic()+a.wait_seconds

def idle():
 line=subprocess.check_output(['nvidia-smi','-i','0','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True,timeout=10).strip();uuid,mem,util=[x.strip() for x in line.split(',')]
 apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True,timeout=10)
 return int(mem)<=512 and int(util)==0 and uuid not in apps,line
try:
 # Catch packaging/import defects without exposing an occupied GPU.
 cpu_cmd=[sys.executable,str(ROOT/'scripts/docker_worker.py'),'--job-id',cpu_job,'--image',image,'--expected-image-id',actual,'--timeout','120','--program','diagnostics/dgx_limits_2026-11-04/import_worker_cpu.py']
 cpu=subprocess.run(cpu_cmd,cwd=ROOT)
 report['stages'].append({'job_id':cpu_job,'gpu_used':False,'exit_code':cpu.returncode})
 if cpu.returncode:raise RuntimeError('CPU import failed; inspect before any GPU stage')
 for name,profile,program,needs_input in steps:
  consecutive=0
  while consecutive<2:
   if time.monotonic()>=deadline:raise TimeoutError('No adequate idle window before deadline')
   free,snapshot=idle();consecutive=consecutive+1 if free else 0
   print(json.dumps({'waiting_for':name,'gpu':snapshot,'idle':free}),flush=True)
   if consecutive<2:time.sleep(30)
  cmd=[sys.executable,str(ROOT/'scripts/docker_worker.py'),'--job-id',name,'--image',image,'--expected-image-id',actual,'--gpu','0','--timeout','300','--profile',profile,'--program','diagnostics/dgx_limits_2026-11-04/'+program]
  if needs_input:cmd+=['--input',str(incoming)]
  if profile=='torch-reference':cmd+=['--reference-source',str(ref)]
  # docker_worker independently rechecks idle state immediately before creation.
  r=subprocess.run(cmd,cwd=ROOT)
  report['stages'].append({'job_id':name,'exit_code':r.returncode})
  if r.returncode:raise RuntimeError('Comparison stopped on first failed/refused stage; inspect before retry')
 report['state']='succeeded'
except Exception as e:report.update(state='incomplete',error=repr(e));raise
finally:
 with output.open('x') as f:json.dump(report,f,indent=2)
 print(json.dumps(report),flush=True)
