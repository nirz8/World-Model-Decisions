"""CPU-only build in a dedicated BuildKit container with explicit stop in finally."""
import argparse,json,subprocess,time
from pathlib import Path
import signal
def interrupted(signum, _frame):
    raise KeyboardInterrupt(f'Signal {signum}; stop only this worker/builder')
signal.signal(signal.SIGTERM, interrupted)
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--name',required=True);p.add_argument('--file',required=True);p.add_argument('--tag',required=True);p.add_argument('--timeout',type=int,default=1200);p.add_argument('--resume-as');a=p.parse_args()
import re
assert re.fullmatch(r'wmd-[a-z0-9-]{1,45}',a.name) and 1<=a.timeout<=1800
f=(ROOT/a.file).resolve(strict=True);assert f.is_relative_to(ROOT/'docker')
assert a.tag.startswith('wmd-') and re.fullmatch(r'[a-z0-9:._-]+',a.tag)
if a.resume_as:assert re.fullmatch(r'wmd-[a-z0-9-]{1,55}',a.resume_as)
out=ROOT/'outputs/builds'/(a.resume_as or a.name);out.mkdir(parents=True,exist_ok=False)
def run(args,**kw):return subprocess.run(['docker','buildx',*args],cwd=ROOT,check=True,**kw)
created=False;start=time.monotonic();report={'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'gpu_used':False,'limits':'2 CPU equivalents, 8GiB, max-parallelism1','tag':a.tag}
try:
 if a.resume_as:
  prior=json.loads((ROOT/'outputs/builds'/a.name/'result.json').read_text())
  assert prior['builder_stopped'] and prior['state']=='failed' and prior['tag']==a.tag
  info=json.loads(subprocess.check_output(['docker','inspect','buildx_buildkit_'+a.name+'0'],text=True))[0]
  assert not info['State']['Running'] and info['HostConfig']['CpuQuota']==200000 and info['HostConfig']['Memory']==8*1024**3
  created=True
 else:
  run(['create','--name',a.name,'--driver','docker-container','--driver-opt','memory=8g,memory-swap=8g,cpu-quota=200000,cpu-period=100000,restart-policy=no','--buildkitd-config',str(ROOT/'docker/buildkit.toml')],timeout=30);created=True
 run(['inspect','--bootstrap',a.name],timeout=180)
 with (out/'build.log').open('x') as log:
  run(['build','--builder',a.name,'--load','--progress=plain','--file',str(f),'--tag',a.tag,'.'],stdout=log,stderr=subprocess.STDOUT,timeout=a.timeout)
 report['state']='succeeded';report['image']=json.loads(subprocess.check_output(['docker','image','inspect',a.tag],text=True))[0]['Id']
except Exception as exc:
 report.update(state='failed',error=repr(exc));raise
finally:
 if created:
  try:
   run(['stop',a.name],timeout=30)
   running=subprocess.check_output(['docker','inspect','buildx_buildkit_'+a.name+'0','--format','{{.State.Running}}'],text=True).strip()
   report['builder_stopped']=running=='false'
  except Exception as exc:report['stop_error']=repr(exc)
 report['seconds']=time.monotonic()-start;(out/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
