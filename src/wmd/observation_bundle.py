"""Versioned legal model inputs, independent of simulation and model runtimes."""
import json
from pathlib import Path
from dataclasses import asdict
from .ports import COSMOS_ROBOCASA_V1
from .assets import sha256_file
from .core import digest

IMAGES=('robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image')
PROPRIO={'robot0_gripper_qpos':(2,),'robot0_eef_pos':(3,),'robot0_eef_quat':(4,)}
KEYS=(*IMAGES,*PROPRIO)
PROVENANCE_KEYS={'source_job','source_commit','task','layout','style','seed','boundary','settling_steps'}

def validate_observation(observation):
 import numpy as np
 if set(observation)!=set(KEYS):raise ValueError('Observation must contain exactly the legal image/proprio fields')
 for name in IMAGES:
  x=np.asarray(observation[name])
  if x.shape!=(224,224,3) or x.dtype!=np.uint8:raise ValueError('Expected native uint8 224x224 camera image')
 for name,shape in PROPRIO.items():
  x=np.asarray(observation[name])
  if x.shape!=shape or not np.issubdtype(x.dtype,np.floating) or not np.isfinite(x).all():raise ValueError('Invalid legal proprioception')

def write_bundle(destination,observation,instruction,provenance):
 import numpy as np
 validate_observation(observation)
 if not isinstance(instruction,str) or not instruction.strip() or len(instruction)>4096:raise ValueError('Invalid instruction')
 if not isinstance(provenance,dict) or not set(provenance).issubset(PROVENANCE_KEYS):raise ValueError('Unknown/private provenance field')
 path=Path(destination);path.mkdir(parents=True,exist_ok=False)
 np.savez_compressed(path/'observation.npz',**observation)
 manifest={'schema_version':'wmd.observation.v1','interface':asdict(COSMOS_ROBOCASA_V1),'instruction':instruction,
  'file':'observation.npz','sha256':sha256_file(path/'observation.npz'),'bytes':(path/'observation.npz').stat().st_size,
  'provenance':provenance,'preprocessing':'raw native cameras; official Cosmos adapter performs orientation/JPEG/resize'}
 manifest['digest']=digest(manifest)
 (path/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 return manifest

def read_bundle(directory):
 import numpy as np
 path=Path(directory);manifest=json.loads((path/'manifest.json').read_text())
 expected={'schema_version','interface','instruction','file','sha256','bytes','provenance','preprocessing','digest'}
 if set(manifest)!=expected:raise ValueError('Unexpected bundle manifest fields')
 recorded=manifest['digest'];plain={k:v for k,v in manifest.items() if k!='digest'}
 if digest(plain)!=recorded or manifest['schema_version']!='wmd.observation.v1' or manifest['interface']!=asdict(COSMOS_ROBOCASA_V1):raise ValueError('Bundle identity mismatch')
 if manifest['file']!='observation.npz' or not set(manifest['provenance']).issubset(PROVENANCE_KEYS):raise ValueError('Invalid bundle fields')
 file=path/'observation.npz'
 if not 0<manifest['bytes']<600000 or file.stat().st_size!=manifest['bytes'] or sha256_file(file)!=manifest['sha256']:raise ValueError('Observation content identity mismatch')
 with np.load(file,allow_pickle=False) as values:observation={k:values[k] for k in values.files}
 validate_observation(observation)
 return observation,manifest
