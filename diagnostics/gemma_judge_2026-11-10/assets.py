"""Download only the pinned model assets in two bounded, inventoried stages."""
import hashlib
import json
import os
from pathlib import Path
from huggingface_hub import snapshot_download

config=json.loads(Path('/workspace/configs/gemma-judge-2026-11-10.json').read_text())
mode=os.environ['WMD_GEMMA_MODE']
patterns=['*.json','*.jinja','*.model','README.md'] if mode=='metadata' else ['*.safetensors']
snapshot_download(config['model']['id'],revision=config['model']['revision'],local_dir='/model',
                  allow_patterns=patterns,max_workers=2)
inventory={}
for p in sorted(Path('/model').iterdir()):
    if p.is_file():
        h=hashlib.sha256()
        with p.open('rb') as f:
            for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
        inventory[p.name]={'bytes':p.stat().st_size,'sha256':h.hexdigest()}
size=sum(x['bytes'] for x in inventory.values())
assert size<=config['model_max_bytes']
if mode=='download':
    index=json.loads(Path('/model/model.safetensors.index.json').read_text())
    assert set(index['weight_map'].values())=={n for n in inventory if n.endswith('.safetensors')}
Path('/out/assets.json').write_text(json.dumps({'model':config['model'],'stage':mode,'bytes':size,
                                              'files':inventory},indent=2)+'\n')
print(json.dumps({'stage':mode,'bytes':size,'files':len(inventory)}))
