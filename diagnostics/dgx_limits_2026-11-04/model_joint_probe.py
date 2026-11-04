"""One joint candidate from one legal observation; no policy rollout or training."""
import json,os,time,traceback
from pathlib import Path
import numpy as np
import torch
import threading
import pynvml
from wmd.assets import sha256_file
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.observation_bundle import read_bundle

out=Path('/outputs');began=time.monotonic();stage='read_input'
report={'scope':'single engineering joint prediction; native numerical/behavioral parity unqualified','seed':195,
 'torch':torch.__version__,'cuda':torch.version.cuda,'device':torch.cuda.get_device_name(),'precision':os.environ['WMD_REFERENCE_DTYPE']}
torch.cuda.reset_peak_memory_stats()
pynvml.nvmlInit()
handle=pynvml.nvmlDeviceGetHandleByIndex(int(os.environ['CUDA_VISIBLE_DEVICES']))
stop=threading.Event();samples=[]
def monitor():
 while not stop.is_set():
  samples.append(pynvml.nvmlDeviceGetMemoryInfo(handle).used)
  stop.wait(.2)
thread=threading.Thread(target=monitor,daemon=True);thread.start()
try:
 observation,manifest=read_bundle('/inputs');report['input_digest']=manifest['digest'];report['instruction']=manifest['instruction']
 stage='load_model';start=time.monotonic()
 model=CosmosCandidateModel(execution_profile=os.environ.get('WMD_EXECUTION_PROFILE','torch-reference'),precision=report['precision'],workspace=os.environ.get('WMD_COSMOS_SOURCE','/opt/cosmos-policy'))
 torch.cuda.synchronize();report['load_seconds']=time.monotonic()-start
 report['runtime_profile']=model.runtime_profile
 stage='generate_joint_candidate';start=time.monotonic();result=model.generate(observation,manifest['instruction'],195)
 torch.cuda.synchronize();report['joint_seconds']=time.monotonic()-start
 arrays={'actions':np.asarray(result['actions'])};future_info={}
 for name,value in result['future_image_predictions'].items():
  original_dtype=str(value.dtype)
  if isinstance(value,torch.Tensor):
   value=value.detach().cpu()
   if value.dtype==torch.bfloat16:value=value.float()
   value=value.numpy()
  value=np.asarray(value);assert np.isfinite(value).all()
  arrays[name]=value;future_info[name]={'shape':list(value.shape),'original_dtype':original_dtype,'stored_dtype':str(value.dtype),'min':float(value.min()),'max':float(value.max())}
 assert set(future_info)=={'future_wrist_image','future_image','future_image2'}, 'Unexpected decoded camera slots'
 score=float(result['value_prediction']);assert np.isfinite(score) and 0<=score<=1
 from wmd.candidate_bundle import write_candidate
 candidate_manifest=write_candidate(out/'candidate-bundle',arrays,manifest['digest'],195,score,model.runtime_profile)
 report['candidate_manifest']=candidate_manifest
 np.savez_compressed(out/'candidate.npz',**arrays)
 report.update(completed=True,forecast_steps=32,actions_shape=list(arrays['actions'].shape),value_prediction=score,
  future_images=future_info,candidate_bytes=(out/'candidate.npz').stat().st_size,candidate_sha256=sha256_file(out/'candidate.npz'))
except Exception as exc:
 report.update(completed=False,failed_stage=stage,error=type(exc).__name__+': '+str(exc));raise
finally:
 stop.set();thread.join();report['whole_device_sampled_peak_bytes']=max(samples,default=0);report['whole_device_sample_interval_seconds']=.2
 report.update(total_seconds=time.monotonic()-began,peak_torch_allocated_bytes=torch.cuda.max_memory_allocated(),
  peak_torch_reserved_bytes=torch.cuda.max_memory_reserved(),memory_scope='Torch allocator peaks, not sampled whole-device peak')
 (out/'model-joint.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report),flush=True)
