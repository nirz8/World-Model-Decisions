"""Durable tmux coordinator with per-trial checkpoints, no failed-slot retry."""
import argparse,fcntl,json,os,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path('/raid/users_data/nsassy/World-Model-Decisions');BASE=ROOT/'outputs/mug_release_varied_2026-11-16';SOURCE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SOURCE/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch,write_once
from wmd.mug_release_varied import ORIGINS,PLANS,case,require_protocol
p=argparse.ArgumentParser();p.add_argument('--detach',action='store_true');p.add_argument('--coordinator',action='store_true');p.add_argument('--serial',type=int,default=1);p.add_argument('--origin',type=int,choices=ORIGINS);p.add_argument('--stage',choices=('prefix','branch'));p.add_argument('--plan',choices=PLANS,default='here');p.add_argument('--repeat',type=int,choices=(0,1),default=0);p.add_argument('--series',action='store_true');a=p.parse_args()
assert SOURCE==BASE/'source' and os.getuid()==1005
cfg=json.loads((BASE/'input/protocol.json').read_text());require_protocol(cfg);freeze=json.loads((BASE/'freeze.json').read_text())
end=datetime.fromisoformat(cfg['hard_stop_utc']).timestamp();cutoff=datetime.fromisoformat(cfg['no_new_jobs_after_utc']).timestamp()
def hashes():
    assert all(sha256_file(SOURCE/n)==h for n,h in freeze['source_sha256'].items())
    assert all(sha256_file(BASE/'input'/n)==h for n,h in freeze['input_sha256'].items())
def guarded():
    if (BASE/'PAUSE').exists():return 'pause_requested'
    if time.time()>=cutoff or time.time()+330>=end:return 'window_end'
    return None

def atomic(path,data):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');os.replace(tmp,path)
def slot_id(origin,stage,plan='here',repeat=0):
    return f'mr03-e{origin}-prefix' if stage=='prefix' else f'mr03-e{origin}-{plan}-r{repeat}'
def terminal(name):
    job=ROOT/'outputs/jobs'/name
    if (job/'result.json').exists():
        result=json.loads((job/'result.json').read_text());assert result['state']=='succeeded',f'Closed failed slot: {name}'
        ep=json.loads((BASE/'artifacts'/name/'episode.json').read_text());assert ep['completed'];return True
    if job.exists():raise RuntimeError(f'Existing nonterminal slot {name}; inspect/wait rather than rerun')
    return False

def checkpoint(status,phase):
    rows={}
    for path in sorted((BASE/'artifacts').glob('*')):
        if (path/'episode.json').exists():
            e=json.loads((path/'episode.json').read_text());rows[path.name]={k:e.get(k) for k in ('origin','stage','plan','repeat','status','success','prefix_available','held_precondition','actions_executed','seconds','error')}
    atomic(BASE/'checkpoint.json',{'status':status,'phase':phase,'updated_utc':datetime.now(timezone.utc).isoformat(),'slots':rows,'hard_stop_utc':cfg['hard_stop_utc']})

hashes()
if a.detach:
    assert a.origin is None and not a.coordinator
    name=f'mr03-coordinator-{a.serial:02d}';timeout=min(cfg['coordinator_timeout_seconds'],int(end-time.time())-30);assert timeout>0
    job,_=launch(ROOT/'outputs/jobs',name,[sys.executable,str(Path(__file__).resolve()),'--coordinator','--serial',str(a.serial)],timeout,ROOT,SOURCE/'scripts/run_job.py',detach=True)
    print(json.dumps({'job':str(job),'tmux_socket':'wmd','tmux_session':'wmd-'+name,'hard_stop':cfg['hard_stop_utc']}));sys.exit(0)
if a.coordinator:
    started=time.monotonic();status='running';phase='prefix';checkpoint(status,phase)
    try:
        for first in range(222,230,2):
            stop=guarded()
            if stop:status=stop;break
            procs=[]
            for origin in (first,first+1):
                name=slot_id(origin,'prefix')
                if not terminal(name):procs.append(subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--origin',str(origin),'--stage','prefix']))
            codes=[x.wait() for x in procs];checkpoint(status,phase)
            if any(codes):raise RuntimeError('Prefix worker failed; no automatic retry')
        if status=='running':
            # Freeze every prepared command/reference before any release branch.
            phase='branch';names=[slot_id(o,'prefix') for o in ORIGINS]
            current={'schema':'wmd.varied-prefix-freeze.v1','files':{str(p.relative_to(BASE)):sha256_file(p) for n in names for p in (BASE/'artifacts'/n).rglob('*') if p.is_file()}}
            path=BASE/'prefix-freeze.json'
            if path.exists():assert current==json.loads(path.read_text())
            else:write_once(path,current)
            for first in range(222,230,2):
                stop=guarded()
                if stop:status=stop;break
                procs=[subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--origin',str(o),'--series']) for o in (first,first+1)]
                codes=[x.wait() for x in procs];checkpoint(status,phase)
                if any(codes):raise RuntimeError('Branch worker failed; no automatic retry')
                if guarded():status=guarded();break
            if status=='running':status='completed'
    except BaseException as exc:
        status='stopped';checkpoint(status,phase);write_once(BASE/f'coordinator-{a.serial:02d}-result.json',{'status':status,'phase':phase,'error':repr(exc),'seconds':time.monotonic()-started});raise
    checkpoint(status,phase);result={'status':status,'phase':phase,'seconds':time.monotonic()-started,'model_calls':0,'hard_stop_utc':cfg['hard_stop_utc']}
    write_once(BASE/f'coordinator-{a.serial:02d}-result.json',result);print(json.dumps(result));sys.exit(0)
assert a.origin is not None;spec=case(cfg,a.origin)
if a.series:
    ep=json.loads((BASE/'artifacts'/slot_id(a.origin,'prefix')/'episode.json').read_text())
    if not ep.get('prefix_available'):
        write_once(BASE/f'e{a.origin}-unavailable.json',{'origin':a.origin,'reason':'Prefix decision unavailable; no replacement','prefix_episode':slot_id(a.origin,'prefix')});sys.exit(0)
    sequence=[(plan,0) for plan in PLANS]+[(x['plan'],1) for x in cfg['repeat_controls'] if x['origin']==a.origin]
    for plan,repeat in sequence:
        if guarded():break
        name=slot_id(a.origin,'branch',plan,repeat)
        if terminal(name):continue
        code=subprocess.call([sys.executable,str(Path(__file__).resolve()),'--origin',str(a.origin),'--stage','branch','--plan',plan,'--repeat',str(repeat)])
        if code:sys.exit(code)
    sys.exit(0)
assert a.stage is not None;name=slot_id(a.origin,a.stage,a.plan,a.repeat)
if terminal(name):sys.exit(0)
assert guarded() is None,'Paused or deadline; no job launched'
gpu=spec['gpu'];lock=(ROOT/'tmp'/f'gpu-{gpu}.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
excluded=json.loads((ROOT/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids'];before=None
for _ in range(31):
    observed=subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
    uuid,used,util=[x.strip() for x in observed.split(',')];assert uuid not in excluded
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    if int(used)<=512 and int(util)==0 and uuid not in apps:before=observed;break
    time.sleep(2)
assert before is not None,'No idle GPU acquired; no job created'
if a.stage=='branch':
    f=json.loads((BASE/'prefix-freeze.json').read_text());assert all(sha256_file(BASE/n)==h for n,h in f['files'].items())
image=ROOT/'containers/sif/wmd-sim-f32f0febcb93.sif';identity=json.loads(image.with_suffix('.json').read_text());assert sha256_file(image)==identity['sif_sha256']
out=BASE/'artifacts'/name;out.mkdir(parents=True);work=ROOT/'tmp'/name;work.mkdir()
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--net','--network','none','--pwd','/workspace','--workdir',str(work),'--nv']
binds=[(SOURCE/'src','/workspace/src'),(SOURCE/'configs','/workspace/configs'),(SOURCE/'diagnostics/mug_release_varied_2026-11-16','/workspace/diagnostics/mug_release_varied_2026-11-16'),(BASE/'input','/calibration'),(ROOT/'data/robocasa/prepared/assets','/opt/robocasa/robocasa/models/assets')]
if a.stage=='branch':binds.append((BASE/'artifacts'/slot_id(a.origin,'prefix'),'/prefixes'))
if a.repeat:binds.append((BASE/'artifacts'/slot_id(a.origin,'branch',a.plan,0),'/recorded'))
for orig,dest in binds:assert orig.is_dir();cmd+=['--bind',f'{orig}:{dest}:ro']
for orig,dest in [(ROOT/'containers/source/robocasa-readonly/robocasa/models/objects/objects.py','/opt/robocasa/robocasa/models/objects/objects.py'),(ROOT/'containers/source/robosuite-lifecycle/robosuite/environments/base.py','/opt/robosuite/robosuite/environments/base.py')]:
    assert orig.is_file();cmd+=['--bind',f'{orig}:{dest}:ro']
libs={Path(line.split('=>',1)[1].strip()).resolve() for line in subprocess.check_output(['/sbin/ldconfig','-p'],text=True).splitlines() if 'libnvidia-gpucomp.so' in line and '=>' in line};assert len(libs)==1;lib=libs.pop();vendor=Path('/usr/share/glvnd/egl_vendor.d/10_nvidia.json');assert vendor.is_file()
cmd+=['--bind',f'{lib}:/opt/wmd-nvidia/{lib.name}:ro','--bind',f'{vendor}:{vendor}:ro','--bind',f'{out}:/outputs:rw']
envs=['PYTHONPATH=/workspace/src:/opt/robocasa:/opt/robosuite','PYTHONDONTWRITEBYTECODE=1','OMP_NUM_THREADS=2','OPENBLAS_NUM_THREADS=2','MKL_NUM_THREADS=2','MPLCONFIGDIR=/tmp/mpl','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1',f'CUDA_VISIBLE_DEVICES={gpu}',f'MUJOCO_EGL_DEVICE_ID={gpu}','MUJOCO_GL=egl','PYOPENGL_PLATFORM=egl','LD_LIBRARY_PATH=/opt/wmd-nvidia:/.singularity.d/libs',f'__EGL_VENDOR_LIBRARY_FILENAMES={vendor}']
envfile=out/'container.env';envfile.write_text('\n'.join(envs)+'\n');cmd+=['--env-file',str(envfile),str(image),'python','-B','/workspace/diagnostics/mug_release_varied_2026-11-16/worker.py','--origin',str(a.origin),'--stage',a.stage,'--plan',a.plan,'--repeat',str(a.repeat)]
write_once(out/'provenance.json',{'origin':a.origin,'stage':a.stage,'plan':a.plan,'repeat':a.repeat,'source_snapshot':str(SOURCE),'freeze_sha256':sha256_file(BASE/'freeze.json'),'gpu_before':before,'gpu':gpu,'sif_sha256':identity['sif_sha256'],'objects_patch_sha256':sha256_file(ROOT/'containers/source/robocasa-readonly/robocasa/models/objects/objects.py'),'lifecycle_patch_sha256':sha256_file(ROOT/'containers/source/robosuite-lifecycle/robosuite/environments/base.py'),'gpu_library_sha256':sha256_file(lib)})
cpus=sorted(os.sched_getaffinity(0));offset=2*(gpu-1);os.sched_setaffinity(0,cpus[offset:offset+2]);os.environ['SINGULARITY_CACHEDIR']=str(ROOT/'cache/singularity');os.environ['SINGULARITY_TMPDIR']=str(ROOT/'tmp')
job,result=launch(ROOT/'outputs/jobs',name,cmd,min(240,int(end-time.time())-60),ROOT,SOURCE/'scripts/run_job.py')
(out/'gpu-after.txt').write_text(subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True))
print(json.dumps({'job':name,'result':result}),flush=True);sys.exit(0 if result['state']=='succeeded' else 1)
