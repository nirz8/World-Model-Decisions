"""Immutable full Cosmos candidate pairs for independent model/simulator workers."""
from dataclasses import asdict
from pathlib import Path
import json,re
from .assets import sha256_file
from .core import digest
from .ports import COSMOS_ROBOCASA_V1
CAMERAS=('future_wrist_image','future_image','future_image2')

def validate_arrays(arrays):
 import numpy as np
 if set(arrays)!={'actions',*CAMERAS}:raise ValueError('Unexpected candidate arrays')
 a=np.asarray(arrays['actions'])
 if a.shape!=(32,7) or not np.issubdtype(a.dtype,np.floating) or not np.isfinite(a).all():raise ValueError('Expected full32 finite actions')
 for name in CAMERAS:
  a=np.asarray(arrays[name])
  if a.shape!=(224,224,3) or a.dtype!=np.uint8:raise ValueError('Expected decoded uint8 future camera')

def write_candidate(destination,arrays,input_digest,seed,value,runtime_profile):
 import numpy as np
 validate_arrays(arrays)
 if not re.fullmatch('[0-9a-f]{64}',input_digest):raise ValueError('Invalid conditioning digest')
 if type(seed)!=int or seed<0 or not np.isfinite(value) or not 0<=value<=1:raise ValueError('Invalid candidate seed/value')
 p=Path(destination);p.mkdir(parents=True,exist_ok=False)
 np.savez_compressed(p/'candidate.npz',**arrays)
 m={'schema_version':'wmd.candidate.v1','interface':asdict(COSMOS_ROBOCASA_V1),'input_digest':input_digest,'seed':seed,
 'value':float(value),'runtime_profile':runtime_profile,'file':'candidate.npz','sha256':sha256_file(p/'candidate.npz'),
 'bytes':(p/'candidate.npz').stat().st_size,'camera_contract':'cosmos.decoded_rgb224.upright.wrist_left_right.v1'}
 m['digest']=digest(m);(p/'manifest.json').write_text(json.dumps(m,indent=2,allow_nan=False)+'\n');return m

def read_candidate(directory,input_digest):
 import numpy as np
 p=Path(directory);m=json.loads((p/'manifest.json').read_text())
 keys={'schema_version','interface','input_digest','seed','value','runtime_profile','file','sha256','bytes','camera_contract','digest'}
 if set(m)!=keys or digest({k:v for k,v in m.items() if k!='digest'})!=m['digest']:raise ValueError('Candidate manifest identity mismatch')
 if m['schema_version']!='wmd.candidate.v1' or m['interface']!=asdict(COSMOS_ROBOCASA_V1) or m['input_digest']!=input_digest:raise ValueError('Candidate conditioning or interface mismatch')
 if m['file']!='candidate.npz' or m['camera_contract']!='cosmos.decoded_rgb224.upright.wrist_left_right.v1':raise ValueError('Unknown file/camera contract')
 f=p/'candidate.npz'
 if not 0<m['bytes']<600000 or f.stat().st_size!=m['bytes'] or sha256_file(f)!=m['sha256']:raise ValueError('Candidate content mismatch')
 if type(m['seed'])!=int or m['seed']<0 or not np.isfinite(m['value']) or not 0<=m['value']<=1:raise ValueError('Invalid seed/value')
 with np.load(f,allow_pickle=False) as z:arrays={k:z[k] for k in z.files}
 validate_arrays(arrays);return arrays,m
