"""Meaningful transfer checks: legal input roundtrip, contamination and corruption."""
import json,tempfile
from pathlib import Path
import numpy as np
from wmd.observation_bundle import IMAGES,PROPRIO,write_bundle,read_bundle

obs={k:np.zeros((224,224,3),dtype=np.uint8) for k in IMAGES}
obs.update({k:np.zeros(shape,dtype=np.float64) for k,shape in PROPRIO.items()})
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);bundle=root/'legal';write_bundle(bundle,obs,'Turn off the microwave',{'seed':195,'boundary':'initial'})
 restored,manifest=read_bundle(bundle);assert all(np.array_equal(obs[k],restored[k]) for k in obs)
 for candidate,metadata in [(dict(obs,success=np.array(True)),{}),(obs,{'outcome':True})]:
  try:write_bundle(root/'rejected',candidate,'instruction',metadata)
  except ValueError:pass
  else:raise AssertionError('Private field accepted')
 with (bundle/'observation.npz').open('ab') as f:f.write(b'corruption')
 try:read_bundle(bundle)
 except ValueError:pass
 else:raise AssertionError('Corruption accepted')
report={'passed':True,'checks':['exact legal roundtrip','private observation rejected','private provenance rejected','file corruption rejected'],'scope':'artifact contract only; not scientific or model qualification'}
Path('/outputs/bundle-checks.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
