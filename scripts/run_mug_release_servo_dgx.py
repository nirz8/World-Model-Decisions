"""Simulation-only finite pilot with explicit source/input locks and idleness wait."""
import argparse,fcntl,json,math,os,subprocess,sys,time
from pathlib import Path
ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions');SOURCE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SOURCE/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch,write_once
from wmd.mug_release_opportunity import ORIGINS,case_id,slots
from wmd.mug_release_servo import require_protocol,calibration_gate

p=argparse.ArgumentParser();p.add_argument('--detach',action='store_true');p.add_argument('--coordinator',action='store_true');p.add_argument('--origin',type=int,choices=ORIGINS);p.add_argument('--slot',type=int);a=p.parse_args()
BASE=ROOT/'outputs/mug_release_servo_2026-11-16';assert SOURCE==BASE/'source' and os.getuid()==1005
cfg=json.loads((SOURCE/'configs/mug-release-servo-2026-11-16.json').read_text());require_protocol(cfg)
freeze=json.loads((BASE/'freeze.json').read_text())
assert all(sha256_file(SOURCE/n)==h for n,h in freeze['source_sha256'].items())
assert all(sha256_file(BASE/'input'/n)==h for n,h in freeze['input_sha256'].items())
if a.detach:
    assert not a.coordinator and a.origin is None
    job,_=launch(ROOT/'outputs/jobs','mr02-coordinator',[sys.executable,str(Path(__file__).resolve()),'--coordinator'],7200,ROOT,SOURCE/'scripts/run_job.py',detach=True)
    print(json.dumps({'job':str(job),'detached':True}));sys.exit(0)
if a.coordinator:
    assert a.origin is None
    start=time.monotonic();waves=[]
    calibrations=cfg['calibration_slots']
    workers=[(x,subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--origin',str(x['origin']),'--slot',str(x['slot'])])) for x in calibrations]
    checks=[]
    for cal,proc in workers:
        code=proc.wait();row=slots(cal['origin'])[cal['slot']];cid=case_id(row['origin'],row['grasp'])
        path=BASE/'artifacts'/f'mr02-{cid}-{row["plan"]}-r{row["repeat"]}'
        data=[json.loads(s) for s in (path/'task-trace.jsonl').read_text().splitlines()] if (path/'task-trace.jsonl').exists() else []
        manifest=json.loads((BASE/'input/cases'/cid/'manifest.json').read_text())
        check=calibration_gate(data,manifest['outward']) if code==0 and len(data)>416 else {'pass':False}
        checks.append({'calibration':cal,'exit_code':code,**check})
    write_once(BASE/'calibration-result.json',checks)
    if not all(x['pass'] for x in checks):
        result={'status':'calibration_stopped','calibrations':checks,'seconds':time.monotonic()-start,'model_calls':0}
        write_once(BASE/'coordinator-result.json',result);print(json.dumps(result));sys.exit(1)
    for origins in ((218,219),(220,221)):
        workers=[(o,subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--origin',str(o)])) for o in origins]
        result=[{'origin':o,'exit_code':proc.wait()} for o,proc in workers];waves.extend(result)
        if any(x['exit_code'] for x in result):break
    result={'status':'completed' if len(waves)==4 and all(x['exit_code']==0 for x in waves) else 'stopped','origins':waves,'seconds':time.monotonic()-start,'model_calls':0}
    write_once(BASE/'coordinator-result.json',result);print(json.dumps(result));sys.exit(0 if result['status']=='completed' else 1)
assert a.origin is not None
if a.slot is None:
    results=[]
    for index,row in enumerate(slots(a.origin)):
        if {'origin':a.origin,'slot':index} in cfg['calibration_slots']:
            results.append({'slot':row,'exit_code':0,'ran_in_calibration_stage':True});continue
        code=subprocess.call([sys.executable,str(Path(__file__).resolve()),'--origin',str(a.origin),'--slot',str(index)])
        results.append({'slot':row,'exit_code':code})
        if code:break
    completed=len(results)==len(slots(a.origin)) and all(x['exit_code']==0 for x in results)
    write_once(BASE/f'origin{a.origin}-result.json',{'status':'completed' if completed else 'stopped','slots':results})
    sys.exit(0 if completed else 1)
row=slots(a.origin)[a.slot];cid=case_id(row['origin'],row['grasp']);job_id=f'mr02-{cid}-{row["plan"]}-r{row["repeat"]}'
gpu=cfg['gpu_by_origin'][str(a.origin)]
lock=(ROOT/'tmp'/f'gpu-{gpu}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
excluded=json.loads((ROOT/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
before=None
for _ in range(31):
    observed=subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
    uuid,used,util=[x.strip() for x in observed.split(',')];assert uuid not in excluded
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    if int(used)<=512 and int(util)==0 and uuid not in apps:before=observed;break
    time.sleep(2)
assert before is not None,'Selected GPU did not become idle within60s; no job created'
image=ROOT/'containers/sif/wmd-sim-f32f0febcb93.sif';identity=json.loads(image.with_suffix('.json').read_text());assert sha256_file(image)==identity['sif_sha256']
out=BASE/'artifacts'/job_id;out.mkdir(parents=True);work=ROOT/'tmp'/job_id;work.mkdir()
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--net','--network','none','--pwd','/workspace','--workdir',str(work),'--nv']
binds=[(SOURCE/'src','/workspace/src'),(SOURCE/'configs','/workspace/configs'),(SOURCE/'diagnostics/mug_release_servo_2026-11-16','/workspace/diagnostics/mug_release_servo_2026-11-16'),
    (BASE/'input','/calibration'),(ROOT/'data/robocasa/prepared/assets','/opt/robocasa/robocasa/models/assets')]
for orig,dest in binds:assert orig.is_dir();cmd+=['--bind',f'{orig}:{dest}:ro']
for orig,dest in [(ROOT/'containers/source/robocasa-readonly/robocasa/models/objects/objects.py','/opt/robocasa/robocasa/models/objects/objects.py'),
    (ROOT/'containers/source/robosuite-lifecycle/robosuite/environments/base.py','/opt/robosuite/robosuite/environments/base.py')]:
    assert orig.is_file();cmd+=['--bind',f'{orig}:{dest}:ro']
libs={Path(line.split('=>',1)[1].strip()).resolve() for line in subprocess.check_output(['/sbin/ldconfig','-p'],text=True).splitlines() if 'libnvidia-gpucomp.so' in line and '=>' in line};assert len(libs)==1;lib=libs.pop()
vendor=Path('/usr/share/glvnd/egl_vendor.d/10_nvidia.json');assert vendor.is_file()
cmd+=['--bind',f'{lib}:/opt/wmd-nvidia/{lib.name}:ro','--bind',f'{vendor}:{vendor}:ro','--bind',f'{out}:/outputs:rw']
envs=['PYTHONPATH=/workspace/src:/opt/robocasa:/opt/robosuite','PYTHONDONTWRITEBYTECODE=1','OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2','MPLCONFIGDIR=/tmp/mpl','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1',
    f'CUDA_VISIBLE_DEVICES={gpu}',f'MUJOCO_EGL_DEVICE_ID={gpu}','MUJOCO_GL=egl','PYOPENGL_PLATFORM=egl',f'LD_LIBRARY_PATH=/opt/wmd-nvidia:/.singularity.d/libs',f'__EGL_VENDOR_LIBRARY_FILENAMES={vendor}']
envfile=out/'container.env';envfile.write_text('\n'.join(envs)+'\n');cmd+=['--env-file',str(envfile),str(image),'python','-B','/workspace/diagnostics/mug_release_servo_2026-11-16/worker.py',
    '--origin',str(row['origin']),'--grasp',row['grasp'],'--plan',row['plan'],'--repeat',str(row['repeat'])]
write_once(out/'provenance.json',{'slot':row,'source_snapshot':str(SOURCE),'freeze_sha256':sha256_file(BASE/'freeze.json'),'gpu_before':before,'gpu':gpu,'sif_sha256':identity['sif_sha256'],
    'objects_patch_sha256':sha256_file(ROOT/'containers/source/robocasa-readonly/robocasa/models/objects/objects.py'),'lifecycle_patch_sha256':sha256_file(ROOT/'containers/source/robosuite-lifecycle/robosuite/environments/base.py'),'gpu_library_sha256':sha256_file(lib)})
cpus=sorted(os.sched_getaffinity(0));offset=2*(gpu-1);os.sched_setaffinity(0,cpus[offset:offset+2]);os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
job,result=launch(ROOT/'outputs/jobs',job_id,cmd,240,ROOT,SOURCE/'scripts/run_job.py')
(out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True))
print(json.dumps({'job':job_id,'result':result}),flush=True);sys.exit(0 if result['state']=='succeeded' else 1)
