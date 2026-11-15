"""Native CUDA decoder admission before any new denoising calls; no weights."""
import json
from pathlib import Path
import numpy as np
import torch
from wmd.action_encoding import make_equivalent_frames, require_protocol
from wmd.assets import sha256_file
from wmd.candidate_bundle import read_candidate
from wmd.fixed_forecast import validate_public

cfg=json.loads(Path('/workspace/configs/action-encoding-2026-11-15.json').read_text());require_protocol(cfg)
assert torch.cuda.device_count()==1
pack=validate_public(json.loads(Path('/inputs/pack.json').read_text()))
# This is exactly the pinned decoder's flatten/reshape/mean operation. The model
# worker independently admits it with the installed upstream decoder as well.
def decode(frame):
    x=torch.from_numpy(np.ascontiguousarray(frame)).cuda()
    return x.reshape(1,56,32,7).mean(dim=1)[0].float().cpu().numpy()
rows=[]
try:
    for c in pack['cases']:
        with np.load(Path('/inputs/latents')/(c['id']+'.npz'),allow_pickle=False) as z:raw=z['base']
        frames,admission=make_equivalent_frames(raw[0,:,5],decode,cfg['maximum_rounding_correction'])
        np.savez_compressed(Path('/out')/(c['id']+'.npz'),**frames)
        rows.append({'id':c['id'],'origin':c['origin'],'plan':c['plan_steps'],'admission':admission,
            'file':c['id']+'.npz','sha256':sha256_file(Path('/out')/(c['id']+'.npz'))})
    result={'status':'completed','cases':rows,'generation_calls':0,'new_simulator_trials':0,'device':torch.cuda.get_device_name()}
except BaseException as e:
    result={'status':'failed','error':repr(e),'cases':rows,'generation_calls':0,'new_simulator_trials':0}
    Path('/out/report.json').write_text(json.dumps(result,indent=2)+'\n');raise
Path('/out/report.json').write_text(json.dumps(result,indent=2)+'\n')
