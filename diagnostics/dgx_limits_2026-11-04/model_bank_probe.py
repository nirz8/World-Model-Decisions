"""Two candidate seeds and a repeated seed in one resident reference model."""
import json,os,time
from pathlib import Path
import numpy as np
import torch
from wmd.adapters.cosmos import CosmosCandidateModel
from wmd.observation_bundle import read_bundle
from wmd.candidate_bundle import write_candidate
out=Path('/outputs');obs,m=read_bundle('/inputs');t=time.monotonic();model=CosmosCandidateModel(execution_profile=os.environ.get('WMD_EXECUTION_PROFILE','torch-reference'),precision=os.environ['WMD_REFERENCE_DTYPE'],workspace=os.environ.get('WMD_COSMOS_SOURCE','/opt/cosmos-policy'))
report={'scope':'resident-model engineering repeatability; not a research selection result','load_seconds':time.monotonic()-t,'samples':[]};outputs=[]
for index,seed in enumerate([195,195,196]):
 torch.cuda.reset_peak_memory_stats();start=time.monotonic();r=model.generate(obs,m['instruction'],seed);torch.cuda.synchronize()
 arrays={'actions':np.asarray(r['actions']),**r['future_image_predictions']};d=out/f'sample-{index}'/'candidate-bundle';manifest=write_candidate(d,arrays,m['digest'],seed,r['value_prediction'],model.runtime_profile)
 report['samples'].append({'seed':seed,'generation_started_monotonic':start,'generation_ended_monotonic':time.monotonic(),'seconds':time.monotonic()-start,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved(),'manifest':manifest});outputs.append((arrays,r['value_prediction']))
report['same_seed_exact']={k:bool(np.array_equal(outputs[0][0][k],outputs[1][0][k])) for k in outputs[0][0]};report['same_seed_value_exact']=outputs[0][1]==outputs[1][1]
report['total_seconds_excluding_imports']=time.monotonic()-t
report['different_seed_action_max_abs']=float(np.abs(outputs[0][0]['actions']-outputs[2][0]['actions']).max())
(out/'model-bank.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
