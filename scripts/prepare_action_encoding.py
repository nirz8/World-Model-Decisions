"""Reuse eight archived proposals and legal observations; never collect trials."""
import json
from pathlib import Path
import shutil
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.fixed_forecast import validate_public
from wmd.action_encoding import require_protocol

base=ROOT/'outputs/action_encoding_2026-11-15'
cfg=json.loads((ROOT/'configs/action-encoding-2026-11-15.json').read_text());require_protocol(cfg)
old=ROOT/'outputs/fixed_action_forecast_2026-11-11'
pack=validate_public(json.loads((old/'input/pack.json').read_text()))
incoming=base/'input';incoming.mkdir();(incoming/'latents').mkdir()
for name in ('observations','candidates'):shutil.copytree(old/'input'/name,incoming/name)
ledger=[]
for case in pack['cases']:
    origin=case['origin'];out=old/('e210-02' if origin==210 else f'e{origin}')
    completed=json.loads((out/'completed.json').read_text())
    source=next(x for x in completed['base_controls'] if x['id']==case['id'])
    assert source['exact_actions_images_value']
    path=out/source['trace_file']
    with np.load(path,allow_pickle=False) as z:latent=z['output']
    assert latent.shape==(1,16,11,28,28) and latent.dtype==np.float32 and np.isfinite(latent).all()
    np.savez_compressed(incoming/'latents'/(case['id']+'.npz'),base=latent)
    ledger.append({'id':case['id'],'source_file':str(path.relative_to(ROOT)),'sha256':sha256_file(path)})
(incoming/'pack.json').write_text(json.dumps(pack,indent=2)+'\n')
(base/'source-ledger.json').write_text(json.dumps(ledger,indent=2)+'\n')
# These labels/targets stay outside the model input directory and its mounts.
private=base/'private';private.mkdir();shutil.copy2(old/'private-key.json',private/'key.json')
shutil.copytree(old/'preprocess',private/'targets')
print(json.dumps({'source_plans':len(ledger),'new_model_calls':0,'new_simulator_trials':0}))
