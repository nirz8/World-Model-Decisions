"""Read-only interim legal-picture review; no new inference and no terminal labels."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tarfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_plan_review import RUBRIC
from wmd.core import digest
from wmd.pilot_exchange import publish


def fingerprint(path):
    from PIL import Image
    with Image.open(path) as im:
        im=im.convert('RGB')
        return hashlib.sha256(im.crop((0,28,672,252)).tobytes()+im.crop((0,284,672,508)).tobytes()).hexdigest()


def main():
    import numpy as np
    from PIL import Image,ImageDraw
    from wmd.candidate_bundle import read_candidate
    from wmd.observation_bundle import IMAGES,read_bundle
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--origin',type=int,choices=[210,211,212,213],required=True)
    a=p.parse_args();o=a.origin
    output=ROOT/'outputs/coffee_plan_interim_2026-11-09'/f'origin{o}';output.mkdir(parents=True,exist_ok=False)
    code='''import io,json,sys,tarfile
from pathlib import Path
r=Path('/raid/users_data/nsassy/World-Model-Decisions/outputs/coffee_plan_comparison_2026-11-09/grasp-01')
o=ORIGIN
sources=json.loads((r/'sources.json').read_text())[str(o)]
proposals=json.loads((r/f'origin{o}-proposals.json').read_text())
anchor=sources['anchor_observation'];actual={};files=[]
for c in [195,196,197]:
 session=f'e{o}-full32-c{c}-r0'
 receipt=json.loads((r/f'e{o}-f0/sim-replies'/session/'000001.json').read_text())
 if receipt['total_actions']!=128 or receipt['steps_executed']!=32:raise ValueError('Nominal endpoint unavailable; do not substitute a terminal picture')
 actual[str(c)]=receipt['observation']
for folder,names in [('observations',[anchor,*actual.values()]),('candidates',[x['candidate'] for x in proposals.values()])]:
 for name in names:
  if not name.replace('-','').replace('_','').isalnum():raise ValueError('Unsafe label')
  files.extend((p,f'{folder}/{name}/{p.name}') for p in (r/folder/name).iterdir() if p.is_file())
meta={'origin':o,'anchor':anchor,'proposals':{c:proposals[c]['candidate'] for c in proposals},'actual':actual}
raw=json.dumps(meta).encode()
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as tar:
 info=tarfile.TarInfo('metadata.json');info.size=len(raw);tar.addfile(info,io.BytesIO(raw))
 for path,name in files:tar.add(path,arcname=name,recursive=False)
'''.replace('ORIGIN',str(o))
    archive=output/'legal-pictures.tar.gz'
    with archive.open('xb') as stream:
        subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx','python3 -B -'],input=code.encode(),
                       stdout=stream,stderr=subprocess.PIPE,check=True,timeout=45)
    data=output/'data';data.mkdir()
    with tarfile.open(archive) as tar:
        members=tar.getmembers()
        if len(members)>50 or sum(m.size for m in members)>15000000:raise ValueError('Interim export cap exceeded')
        for m in members:
            p=data/m.name
            if not m.isfile() or Path(m.name).is_absolute() or '..' in Path(m.name).parts or not p.resolve().is_relative_to(data.resolve()) or p.exists():
                raise ValueError('Unsafe interim archive')
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(tar.extractfile(m).read())
    meta=json.loads((data/'metadata.json').read_text());current,m=read_bundle(data/'observations'/meta['anchor'])
    cards=[]
    for c in [195,196,197]:
        arrays,_=read_candidate(data/'candidates'/meta['proposals'][str(c)],m['digest'])
        actual,_=read_bundle(data/'observations'/meta['actual'][str(c)])
        cards.append((c,'predicted',[arrays[k] for k in ['future_image','future_image2','future_wrist_image']]))
        cards.append((c,'actual',[np.flipud(actual[k]) for k in IMAGES]))
    random.Random(47621+o).shuffle(cards);public=[];private={}
    for i,(c,source,future) in enumerate(cards,1):
        identity=f'item{i:04d}';im=Image.new('RGB',(672,508),'white');d=ImageDraw.Draw(im)
        d.text((8,5),identity+'   CURRENT: left / right / wrist',fill='black')
        d.text((8,258),'FUTURE: left / right / wrist   (nominal +32 commands)',fill='black')
        for j,k in enumerate(IMAGES):im.paste(Image.fromarray(np.flipud(current[k])),(224*j,28))
        for j,v in enumerate(future):im.paste(Image.fromarray(v),(224*j,284))
        path=output/(identity+'.png');im.save(path)
        public.append({'id':identity,'image':path.name,'sha256':sha256_file(path),'visual_fingerprint':fingerprint(path)})
        private[identity]={'origin':o,'candidate_seed':c,'source':source}
    pack={'schema_version':'wmd.coffee-interim-review.v1','rubric':RUBRIC,'items':public}
    pack['digest']=digest(pack);publish(output/'public-pack.json',pack)
    publish(output/'private-key.json',{'items':private,'pack_sha256':pack['digest']})
    print(json.dumps({'review_directory':str(output),'items':len(public),'pack_sha256':pack['digest']}))


if __name__=='__main__':main()
