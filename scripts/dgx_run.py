"""Run one bounded, isolated DGX diagnostic with exclusive local GPU selection."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.jobs import launch,write_once

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--job-id',required=True)
 p.add_argument('--image',choices=['core','sim','torch','reference'],required=True)
 p.add_argument('--gpu',type=int)
 p.add_argument('--cpu-offset',type=int,default=0)
 p.add_argument('--timeout',type=int,default=120)
 p.add_argument('--kitchen',action='store_true')
 p.add_argument('--readonly-xml',action='store_true')
 p.add_argument('--context-cleanup',action='store_true')
 p.add_argument('--models',action='store_true')
 p.add_argument('--reference',choices=['float32','float16','bfloat16'])
 p.add_argument('--input-bundle',type=Path)
 p.add_argument('--candidate-bundle',type=Path)
 p.add_argument('--observation-peer',type=Path)
 p.add_argument('--recovery-input',type=Path)
 p.add_argument('--recovery-replay',type=Path)
 p.add_argument('--targeted-input',type=Path)
 p.add_argument('--targeted-replay',type=Path)
 p.add_argument('--placement-input',type=Path)
 p.add_argument('--placement-replay',type=Path)
 p.add_argument('--release-input',type=Path)
 p.add_argument('--release-replay',type=Path)
 p.add_argument('--rc-input',type=Path)
 p.add_argument('--rc-plans',type=Path)
 p.add_argument('--pilot-root',type=Path)
 p.add_argument('--pilot-role',choices=['model','simulator'])
 p.add_argument('--pilot-phase',choices=['competence','branches'])
 p.add_argument('--pilot-session')
 p.add_argument('--comparison-root',type=Path)
 p.add_argument('--comparison-role',choices=['model','simulator'])
 p.add_argument('--comparison-phase')
 p.add_argument('--comparison-session')
 p.add_argument('--replanning-root',type=Path)
 p.add_argument('--replanning-role',choices=['model','simulator'])
 p.add_argument('--replanning-phase')
 p.add_argument('--replanning-session')
 p.add_argument('--grasp-root',type=Path)
 p.add_argument('--grasp-role',choices=['model','simulator'])
 p.add_argument('--grasp-phase')
 p.add_argument('--grasp-session')
 p.add_argument('--sampling-root',type=Path)
 p.add_argument('--sampling-role',choices=['model','simulator'])
 p.add_argument('--sampling-phase')
 p.add_argument('--sampling-session')
 p.add_argument('--completion-root',type=Path)
 p.add_argument('--completion-role',choices=['model','simulator'])
 p.add_argument('--completion-phase')
 p.add_argument('--completion-session')
 p.add_argument('--approach-root',type=Path)
 p.add_argument('--approach-role',choices=['model','simulator'])
 p.add_argument('--approach-phase')
 p.add_argument('--approach-session')
 p.add_argument('--independent-root',type=Path)
 p.add_argument('--independent-role',choices=['model','simulator'])
 p.add_argument('--independent-phase')
 p.add_argument('--independent-session')
 p.add_argument('--coffee-root',type=Path)
 p.add_argument('--coffee-role',choices=['model','simulator'])
 p.add_argument('--coffee-phase')
 p.add_argument('--coffee-session')
 p.add_argument('--contact-root',type=Path)
 p.add_argument('--contact-role',choices=['model','simulator'])
 p.add_argument('--contact-phase')
 p.add_argument('--contact-session')
 p.add_argument('program')
 p.add_argument('arguments',nargs=argparse.REMAINDER)
 a=p.parse_args()
 if a.image=='reference' and a.reference:
  p.error('The sealed reference image must run without a mounted reference environment/source')
 assert ROOT==Path('/raid/users_data/nsassy/World-Model-Decisions') and os.getuid()==1005
 assert 0<a.timeout<=1800 and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',a.job_id)
 program=Path(a.program)
 assert not program.is_absolute() and '..' not in program.parts and program.parts[0]=='diagnostics'
 assert (ROOT/program).is_file()
 for k in ['SINGULARITY_BIND','SINGULARITY_BINDPATH','SINGULARITY_MOUNT']:
  assert not os.environ.get(k), 'Unexpected inherited bind configuration'
 available_cpus=sorted(os.sched_getaffinity(0));assert 0<=a.cpu_offset<=len(available_cpus)-2
 selected_cpus=available_cpus[a.cpu_offset:a.cpu_offset+2]
 os.sched_setaffinity(0,selected_cpus)
 for k,v in [('SINGULARITY_CACHEDIR','cache/singularity'),('SINGULARITY_TMPDIR','tmp')]:os.environ[k]=str(ROOT/v)
 names={'core':'wmd-core-ec9ae1312cd7','sim':'wmd-sim-f32f0febcb93','torch':'pytorch-2.7.0-cu126','reference':'wmd-reference-ab7ca14321c8'}
 image=ROOT/'containers/sif'/(names[a.image]+'.sif')
 identity=json.loads(image.with_suffix('.json').read_text())
 assert sha256_file(image)==identity['sif_sha256'],'Image integrity failure'
 lock=None;gpu_before=None
 if a.gpu is not None:
  assert 0<=a.gpu<8
  lock=(ROOT/'tmp'/f'gpu-{a.gpu}.lock').open('a')
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  gpu_before=subprocess.check_output(['nvidia-smi','-i',str(a.gpu),'--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
  uuid,used,util=[x.strip() for x in gpu_before.split(',')]
  exclusions=json.loads((ROOT/'configs/dgx-exclusions.json').read_text())['excluded_gpu_uuids']
  assert uuid not in exclusions,exclusions.get(uuid)
  apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
  assert int(used)<=512 and int(util)==0 and uuid not in apps,'Selected GPU not idle'
 out=ROOT/'outputs/dgx_limits_2026-11-04'/a.job_id;out.mkdir(parents=True,exist_ok=False)
 work=ROOT/'tmp'/a.job_id;work.mkdir()
 cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd',
      '--net','--network','none','--pwd','/workspace','--workdir',str(work)]
 for source,target in [(ROOT/'src','/workspace/src'),(ROOT/'configs','/workspace/configs'),(ROOT/'diagnostics','/workspace/diagnostics')]:
  cmd+=['--bind',f'{source}:{target}:ro']
 cmd+=['--bind',f'{out}:/outputs:rw','--env','PYTHONPATH=/workspace/src:/opt/robocasa:/opt/robosuite:/opt/cosmos-policy,OMP_NUM_THREADS=2,OPENBLAS_NUM_THREADS=2,MKL_NUM_THREADS=2,PYTHONDONTWRITEBYTECODE=1,HF_HUB_OFFLINE=1,TRANSFORMERS_OFFLINE=1,WANDB_MODE=disabled,MPLCONFIGDIR=/tmp/mpl,PYTORCH_KERNEL_CACHE_PATH=/tmp/torch-kernels']
 extra=None
 if a.gpu is not None:
  cmd+=['--nv','--env',f'CUDA_VISIBLE_DEVICES={a.gpu},MUJOCO_EGL_DEVICE_ID={a.gpu},MUJOCO_GL=egl,PYOPENGL_PLATFORM=egl']
  if a.image=='sim':
   libs={Path(line.split('=>',1)[1].strip()).resolve() for line in subprocess.check_output(['/sbin/ldconfig','-p'],text=True).splitlines() if 'libnvidia-gpucomp.so' in line and '=>' in line}
   assert len(libs)==1
   lib=libs.pop();extra={'path':str(lib),'sha256':sha256_file(lib)}
   vendor=Path('/usr/share/glvnd/egl_vendor.d/10_nvidia.json');assert vendor.is_file()
   cmd+=['--bind',f'{lib}:/opt/wmd-nvidia/{lib.name}:ro','--bind',f'{vendor}:{vendor}:ro',
         '--env',f'LD_LIBRARY_PATH=/opt/wmd-nvidia:/.singularity.d/libs,__EGL_VENDOR_LIBRARY_FILENAMES={vendor}']
 if a.kitchen:
  assets=ROOT/'data/robocasa/prepared/assets';assert assets.is_dir()
  cmd+=['--bind',f'{assets}:/opt/robocasa/robocasa/models/assets:ro']
 if a.readonly_xml:
  patched=ROOT/'containers/source/robocasa-readonly/robocasa/models/objects/objects.py'
  assert patched.is_file()
  cmd+=['--bind',f'{patched}:/opt/robocasa/robocasa/models/objects/objects.py:ro',
        '--bind',f'{ROOT / "external/robocasa-cosmos-policy/robocasa/models/objects/objects.py"}:/workspace/original_objects.py:ro']
 if a.context_cleanup:
  patched=ROOT/'containers/source/robosuite-lifecycle/robosuite/environments/base.py'
  assert patched.is_file()
  cmd+=['--bind',f'{patched}:/opt/robosuite/robosuite/environments/base.py:ro']
 if a.models:
  models=ROOT/'models';assert models.is_dir();cmd+=['--bind',f'{models}:/models:ro']
 python='python'
 if a.image=='reference':
  expected=json.loads((ROOT/'diagnostics/dgx_limits_2026-11-04/evidence/reference-docker-build.json').read_text())
  assert identity['docker_image_id']==expected['image'],'Sealed reference Docker identity differs'
  python='/opt/wmd-python/bin/python'
  cmd+=['--env','WMD_REFERENCE_DTYPE=bfloat16,WMD_EXECUTION_PROFILE=torch-reference,WMD_COSMOS_SOURCE=/opt/cosmos-policy,MUJOCO_GL=disable']
 if a.reference:
  assert a.image=='torch'
  env=ROOT/'containers/python/cosmos-torch270-v4';source=ROOT/'containers/source/cosmos-policy-reference-v3'
  assert (env/'provenance.json').is_file() and (source/'wmd-patches.json').is_file()
  for origin,destination in [(env,'/opt/wmd-python'),(source,'/opt/cosmos-policy'),(ROOT/'external/robocasa-cosmos-policy','/opt/robocasa'),(ROOT/'external/robosuite','/opt/robosuite')]:
   cmd+=['--bind',f'{origin}:{destination}:ro']
  cmd+=['--env',f'WMD_REFERENCE_DTYPE={a.reference}']
  python='/opt/wmd-python/bin/python'
 if a.input_bundle:
  incoming=a.input_bundle.resolve(strict=True)
  assert incoming.is_relative_to(ROOT/'outputs') and incoming.name=='legal-model-input'
  assert {p.name for p in incoming.iterdir()}=={'manifest.json','observation.npz'}
  cmd+=['--bind',f'{incoming}:/inputs:ro']
 if a.observation_peer:
  peer=a.observation_peer.resolve(strict=True)
  assert peer.is_relative_to(ROOT/'outputs') and peer.name in {'legal-model-input','realized-model-input'}
  assert {p.name for p in peer.iterdir()}=={'manifest.json','observation.npz'}
  cmd+=['--bind',f'{peer}:/observation-peer:ro']
 if a.candidate_bundle:
  candidate=a.candidate_bundle.resolve(strict=True)
  assert candidate.is_relative_to(ROOT/'outputs') and candidate.name=='candidate-bundle'
  assert {p.name for p in candidate.iterdir()}=={'manifest.json','candidate.npz'}
  cmd+=['--bind',f'{candidate}:/candidate:ro']
 if a.rc_input or a.rc_plans:
  assert a.rc_input and a.rc_plans
  incoming=a.rc_input.resolve(strict=True);plans=a.rc_plans.resolve(strict=True)
  assert incoming==ROOT/'outputs/release_comparison_2026-11-15/input' and plans==ROOT/'outputs/release_comparison_2026-11-15/plans'
  assert str(program)=='diagnostics/release_comparison_2026-11-15/sim_worker.py'
  assert a.image=='sim' and a.gpu==1 and a.timeout==240 and a.kitchen and a.readonly_xml and a.context_cleanup
  assert not any([a.models,a.reference,a.placement_input,a.placement_replay,a.release_input,a.release_replay,a.recovery_input,a.recovery_replay,a.targeted_input,a.targeted_replay,
   a.pilot_root,a.comparison_root,a.contact_root,a.replanning_root,a.coffee_root,a.grasp_root,a.sampling_root,a.independent_root,a.approach_root,a.completion_root,a.input_bundle,a.candidate_bundle,a.observation_peer])
  cmd+=['--bind',f'{incoming}:/calibration:ro','--bind',f'{plans}:/plans:ro']
 if a.placement_input or a.release_input:
  assert not (a.placement_input and a.release_input)
  assert not (a.placement_input and a.release_replay) and not (a.release_input and a.placement_replay)
  kind='placement_release' if a.release_input else 'placement_repair'
  incoming=(a.release_input or a.placement_input).resolve(strict=True)
  assert incoming==ROOT/f'outputs/{kind}_2026-11-15/input'
  assert str(program)==f'diagnostics/{kind}_2026-11-15/worker.py'
  assert a.image=='sim' and a.gpu==1 and a.timeout==240 and a.kitchen and a.readonly_xml and a.context_cleanup
  assert not any([a.models,a.reference,a.recovery_input,a.recovery_replay,a.targeted_input,a.targeted_replay,
   a.pilot_root,a.comparison_root,a.contact_root,a.replanning_root,a.coffee_root,a.grasp_root,a.sampling_root,
   a.independent_root,a.approach_root,a.completion_root,a.input_bundle,a.candidate_bundle,a.observation_peer])
  cmd+=['--bind',f'{incoming}:/calibration:ro']
  replay_arg=a.release_replay if a.release_input else a.placement_replay
  if replay_arg:
   replay=replay_arg.resolve(strict=True)
   assert replay.parent==ROOT/f'outputs/{kind}_2026-11-15/recorded'
   assert {p.name for p in replay.iterdir()}=={'manifest.json','commands.npz'}
   cmd+=['--bind',f'{replay}:/recorded:ro']
 elif a.placement_replay or a.release_replay:
  p.error('Placement replay requires the frozen placement input root')
 if a.recovery_input or a.targeted_input:
  assert not (a.recovery_input and a.targeted_input)
  assert not (a.targeted_input and a.recovery_replay) and not (a.recovery_input and a.targeted_replay)
  incoming=(a.targeted_input or a.recovery_input).resolve(strict=True)
  kind='targeted_grasp' if a.targeted_input else 'recovery_calibration'
  assert incoming in [ROOT/f'outputs/{kind}_2026-11-12'/n for n in ('input','input02')]
  assert str(program)==f'diagnostics/{kind}_2026-11-12/worker.py'
  assert a.image=='sim' and a.gpu==1 and a.kitchen and a.readonly_xml and a.context_cleanup and not a.models and not a.reference
  assert not any([a.pilot_root,a.comparison_root,a.contact_root,a.replanning_root,a.coffee_root,a.grasp_root,a.sampling_root,a.independent_root,a.approach_root,a.completion_root,a.input_bundle,a.candidate_bundle,a.observation_peer])
  cmd+=['--bind',f'{incoming}:/calibration:ro']
  replay_arg=a.targeted_replay if a.targeted_input else a.recovery_replay
  if replay_arg:
   replay=replay_arg.resolve(strict=True)
   assert replay.parent==ROOT/f'outputs/{kind}_2026-11-12/recorded'
   assert {p.name for p in replay.iterdir()}=={'manifest.json','commands.npz'}
   cmd+=['--bind',f'{replay}:/recorded:ro']
 elif a.recovery_replay or a.targeted_replay:
  p.error('Recovery replay requires the calibrated input root')
 if a.pilot_root or a.comparison_root or a.contact_root or a.replanning_root or a.coffee_root or a.grasp_root or a.sampling_root or a.independent_root or a.approach_root or a.completion_root:
  from wmd.pilot_exchange import label
  assert sum(bool(x) for x in [a.pilot_root,a.comparison_root,a.contact_root,a.replanning_root,a.coffee_root,a.grasp_root,a.sampling_root,a.independent_root,a.approach_root,a.completion_root])==1
  if a.completion_root:
   pilot=a.completion_root.resolve(strict=True);role=a.completion_role;phase=label(a.completion_phase)
   assert pilot.is_relative_to(ROOT/'outputs/grasp_completion_2026-11-12') and role
   assert str(program)==('diagnostics/grasp_completion_2026-11-12/model_worker.py' if role=='model' else 'diagnostics/grasp_completion_2026-11-12/worker.py')
   assert a.gpu==(2 if role=='model' else 1)
  elif a.approach_root:
   pilot=a.approach_root.resolve(strict=True);role=a.approach_role;phase=label(a.approach_phase)
   assert pilot.is_relative_to(ROOT/'outputs/grasp_approaches_2026-11-12') and role
   assert str(program)==('diagnostics/grasp_approaches_2026-11-12/model_worker.py' if role=='model' else 'diagnostics/grasp_approaches_2026-11-12/branch_worker.py')
  elif a.independent_root:
   pilot=a.independent_root.resolve(strict=True);role=a.independent_role;phase=label(a.independent_phase)
   assert pilot.is_relative_to(ROOT/'outputs/independent_cases_2026-11-11') and role
   allowed=['model_worker.py'] if role=='model' else ['prefix_worker.py','branch_worker.py']
   assert program.parent==Path('diagnostics/independent_cases_2026-11-11') and program.name in allowed
  elif a.sampling_root:
   pilot=a.sampling_root.resolve(strict=True);role=a.sampling_role;phase=label(a.sampling_phase)
   assert pilot.is_relative_to(ROOT/'outputs/coffee_sampling_2026-11-11') and role
   assert str(program)==('diagnostics/coffee_sampling_2026-11-11/model_worker.py' if role=='model' else 'diagnostics/coffee_plan_comparison_2026-11-09/worker.py')
  elif a.grasp_root:
   pilot=a.grasp_root.resolve(strict=True);role=a.grasp_role;phase=label(a.grasp_phase)
   assert pilot.is_relative_to(ROOT/'outputs/coffee_plan_comparison_2026-11-09') and role
   assert str(program)=='diagnostics/coffee_plan_comparison_2026-11-09/worker.py'
  elif a.coffee_root:
   pilot=a.coffee_root.resolve(strict=True);role=a.coffee_role;phase=label(a.coffee_phase)
   assert pilot.is_relative_to(ROOT/'outputs/coffee_qualification_2026-11-09') and role
   assert str(program)=='diagnostics/coffee_qualification_2026-11-09/worker.py'
  elif a.replanning_root:
   pilot=a.replanning_root.resolve(strict=True);role=a.replanning_role;phase=label(a.replanning_phase)
   assert pilot.is_relative_to(ROOT/'outputs/replanning_control_2026-11-09') and role
   assert str(program)=='diagnostics/replanning_control_2026-11-09/worker.py'
  elif a.contact_root:
   pilot=a.contact_root.resolve(strict=True);role=a.contact_role;phase=label(a.contact_phase)
   assert pilot.is_relative_to(ROOT/'outputs/contact_decisions_2026-11-08') and role
   assert str(program)=='diagnostics/contact_decisions_2026-11-08/worker.py'
  elif a.comparison_root:
   pilot=a.comparison_root.resolve(strict=True);role=a.comparison_role;phase=label(a.comparison_phase)
   assert pilot.is_relative_to(ROOT/'outputs/comparison_bank_2026-11-05') and role
   assert str(program)=='diagnostics/comparison_bank_2026-11-05/worker.py'
  else:
   pilot=a.pilot_root.resolve(strict=True);role=a.pilot_role;phase=a.pilot_phase
   assert pilot.is_relative_to(ROOT/'outputs/dgx_pilot_2026-11-05') and role and phase
   assert str(program)=='diagnostics/dgx_pilot_2026-11-05/worker.py'
  if role=='model':
   assert a.image=='torch' and a.reference=='bfloat16' and a.models
   control=pilot/phase/'model-control';replies=pilot/phase/'model-replies'
  else:
   assert a.image=='sim' and a.kitchen and a.readonly_xml and a.context_cleanup
   session=label(a.completion_session) if a.completion_root else label(a.approach_session) if a.approach_root else label(a.independent_session if a.independent_root else (a.sampling_session if a.sampling_root else (a.grasp_session if a.grasp_root else (a.coffee_session if a.coffee_root else (a.replanning_session if a.replanning_root else (a.contact_session if a.contact_root else (a.comparison_session if a.comparison_root else a.pilot_session)))))))
   control=pilot/phase/'sim-control'/session;replies=pilot/phase/'sim-replies'/session
   if a.completion_root:
    assert (pilot/'input').is_dir()
    cmd+=['--bind',f'{pilot / "input"}:/calibration:ro']
   if a.replanning_root:
    assert (pilot/'fragments').is_dir()
    cmd+=['--bind',f'{pilot / "fragments"}:/pilot/fragments:ro']
   if a.grasp_root or a.contact_root or a.replanning_root or a.sampling_root or a.independent_root or a.approach_root:
    assert (pilot/'prefixes').is_dir()
    cmd+=['--bind',f'{pilot / "prefixes"}:/pilot/prefixes:ro']
  for origin,destination,mode in [(pilot/'observations','observations','ro' if role=='model' else 'rw'),
                                 (pilot/'candidates','candidates','rw' if role=='model' else 'ro'),
                                 (control,'control','ro'),(replies,'replies','rw')]:
   assert origin.is_dir()
   cmd+=['--bind',f'{origin}:/pilot/{destination}:{mode}']
 elif a.completion_role or a.completion_phase or a.completion_session or a.approach_role or a.approach_phase or a.approach_session or a.independent_role or a.independent_phase or a.independent_session or a.sampling_role or a.sampling_phase or a.sampling_session or a.grasp_role or a.grasp_phase or a.grasp_session or a.coffee_role or a.coffee_phase or a.coffee_session or a.replanning_role or a.replanning_phase or a.replanning_session or a.pilot_role or a.pilot_phase or a.pilot_session or a.comparison_role or a.comparison_phase or a.comparison_session or a.contact_role or a.contact_phase or a.contact_session:
  p.error('Pilot options require an explicit pilot root')
 cmd+=[str(image),python,'-B','/workspace/'+str(program),*a.arguments]
 overlays={x.split(':',1)[0]:sha256_file(x.split(':',1)[0]) for x in cmd if '/containers/source/' in x and x.endswith('.py:ro')}
 write_once(out/'provenance.json',{'cpu_affinity':selected_cpus,'sif':identity,'gpu_before':gpu_before,'extra_driver_library':extra,'source_overlay_sha256':overlays,
   'model_deployment':'sealed-reference' if a.image=='reference' else ('mounted-reference' if a.reference else None),
   'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
   'scope':'DGX rim/handle full-task completion comparison' if a.completion_root else 'DGX privileged mug/handle-targeted grasp diagnostic' if a.targeted_input else 'DGX targeted-grasp CPU mesh preflight' if program.parent==Path('diagnostics/targeted_grasp_2026-11-12') else 'DGX short robot-only recovery calibration' if a.recovery_input else 'DGX grasp approach/timing comparison' if a.approach_root else 'DGX independent CoffeeSetupMug comparison cases' if a.independent_root else 'DGX CoffeeSetupMug5-vs20-step outcome comparison' if a.sampling_root else 'DGX CoffeeSetupMug matched plan comparison' if a.grasp_root else 'DGX CoffeeSetupMug task qualification' if a.coffee_root else 'DGX cached-fragment replanning control' if a.replanning_root else 'DGX fixed later-decision pilot' if a.contact_root else ('DGX exploratory paired-future comparison bank' if a.comparison_root else ('DGX reference research-qualification pilot; not E1 collection' if a.pilot_root else 'DGX pipeline engineering; no scientific collection')),'selection_is_not_hardware_partition':True})
 _,result=launch(ROOT/'outputs/jobs',a.job_id,cmd,a.timeout,ROOT,ROOT/'scripts/run_job.py')
 print(json.dumps({'job_id':a.job_id,'result':result}))
 return 0 if result['state']=='succeeded' else 1

if __name__=='__main__':raise SystemExit(main())
