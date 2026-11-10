"""Build saved-video inputs and separately stored private factual references."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.gemma_judge import PROMPT,PROMPT_SHA,FACTS,validate_public
BASE=ROOT/'outputs/gemma_judge_2026-11-10'
EP=ROOT/'outputs/coffee_followup_2026-11-09/coffee-01/mirror/coffee-01/observations'
OLD=ROOT/'outputs/roboreward_2026-11-10'
NAMES=['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
# Eight sampled saved moments; no interpolated frames.
SPEC=[('counter210',210,[0,16,32,48,64,80,96,128],None,['no','no','no']),
 ('counter211',211,[0,80,160,240,320,400,496,600],None,['no','no','no']),
 ('held212-195',212,[0,16,32,48,64,80,96,128],'212-regression195',['yes','no','no']),
 ('held212-196',212,[0,16,32,48,64,80,96,128],'212-regression196',['yes','no','no']),
 ('positioned212',212,[0,32,64,96,128,144,160,176],None,['yes','yes','no']),
 ('released212',212,[0,48,96,128,176,208,224,242],None,['yes','yes','yes']),
 ('released214',214,[0,48,96,144,192,224,240,250],None,['yes','yes','yes']),
 ('released215',215,[0,48,96,144,208,240,256,260],None,['yes','yes','yes']),
 ('released217',217,[0,48,96,144,208,240,256,261],None,['yes','yes','yes'])]
def write(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2);f.write('\n')
p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['collect','pack']);a=p.parse_args()
if a.stage=='collect':
    BASE.mkdir();incoming=BASE/'preprocess-input';incoming.mkdir();(incoming/'observations').mkdir()
    selected={(o,t) for _,o,times,_,_ in SPEC for t in times}
    selected|={(o,t) for o in (210,211,212,213) for t in (0,16,32,48,64,80,96)}
    inventory={};spec={'observations':{}}
    for origin,action in sorted(selected):
        raw=EP/f'e{origin}-obs{action:04d}'/'observation.npz'
        digest=sha256_file(raw);dest=incoming/'observations'/digest;dest.mkdir(exist_ok=True)
        shutil.copy2(raw,dest/'observation.npz');spec['observations'][digest]=digest
        inventory[f'{origin}:{action}']={'path':str(raw.relative_to(ROOT)),'sha256':digest}
    write(incoming/'spec.json',spec);write(BASE/'source-inventory.json',inventory)
    print(json.dumps({'saved_observations':len(inventory)}));sys.exit(0)
inventory=json.loads((BASE/'source-inventory.json').read_text())
report=json.loads((BASE/'preprocess/report.json').read_text())
assert report['source_functions_sha256']==json.loads((ROOT/'outputs/judge_qualification_2026-11-10/preprocess/report.json').read_text())['source_functions_sha256']
def actual(origin,action):
    h=inventory[f'{origin}:{action}']['sha256'];path=BASE/'preprocess'/(h+'.npz')
    assert sha256_file(path)==report['files'][path.name]['sha256']
    with np.load(path,allow_pickle=False) as z:return [z[n].copy() for n in NAMES]
lookup={}
private=json.loads((OLD/'private-key.json').read_text())
for stage in ('development','plans'):
    pack=json.loads((OLD/(stage+'-input/pack.json')).read_text());byid={c['id']:c for c in pack['cases']}
    for k in private[stage]:
        if k['id'] in byid:lookup[k['source_key']]=(stage,byid[k['id']]['target'])
def old_endpoint(key):
    stage,ds=lookup[key];out=[]
    for d in ds:
        p=OLD/(stage+'-input/images')/d['file'];assert sha256_file(p)==d['sha256']
        out.append(np.asarray(Image.open(p).convert('RGB')))
    return out
store=BASE/'image-store';store.mkdir()
def image(a):
    assert a.shape==(224,224,3) and a.dtype==np.uint8
    b=io.BytesIO();Image.fromarray(a).save(b,format='PNG');raw=b.getvalue();h=hashlib.sha256(raw).hexdigest()
    p=store/(h+'.png')
    if not p.exists():p.write_bytes(raw)
    return {'file':p.name,'sha256':h}
cases=[];keys=[]
def case(source,origin,times,frames,kind,reference):
    cid=hashlib.sha256(('gemma-facts-v1:'+source).encode()).hexdigest()[:24]
    c={'id':cid,'views':[[image(f[v]) for f in frames] for v in range(3)],'frame_indices':times,'fps':20.0}
    cases.append(c);keys.append({'id':cid,'source':source,'origin':origin,'kind':kind,'reference':dict(zip(FACTS,reference))})
    return c
for name,o,times,end,refs in SPEC:
    frames=[actual(o,t) for t in times]
    if end:frames[-1]=old_endpoint(end)
    case(name,o,times,frames,'real',refs)
black=[np.zeros((224,224,3),np.uint8)]*3
case('black',None,[0,16,32,48,64,80,96,128],[black]*8,'black',['unclear']*3)
case('missing-final212',212,[0,16,32,48,64,80,96,128],
     [actual(212,t) for t in (0,16,32,48,64,80,96)]+[black],'missing',['unclear']*3)
release=next(c for c,k in zip(cases,keys) if k['source']=='released212')
repeat=dict(release,id=hashlib.sha256(b'gemma-facts-v1:repeat-released212').hexdigest()[:24]);cases.append(repeat)
keys.append({'id':repeat['id'],'source':'repeat-released212','origin':212,'kind':'repeat',
             'repeat_of':release['id'],'reference':dict(zip(FACTS,['yes']*3))})
for o in (210,211,212,213):
    refs=['yes','no','no'] if o in (210,213) else [None]*3
    case(f'predicted-{o}-195',o,[0,16,32,48,64,80,96,128],
         [actual(o,t) for t in (0,16,32,48,64,80,96)]+[old_endpoint(f'predicted-{o}-195')],'generated',refs)
first={keys[0]['id'],release['id']};stages={};private_stages={}
groups={'compatibility':[i for i in range(12) if cases[i]['id'] in first],
        'qualification':[i for i in range(12) if cases[i]['id'] not in first],
        'generated':list(range(12,16)),'audit':list(range(16))}
for stage,indices in groups.items():
    dest=BASE/(stage+'-input');dest.mkdir();(dest/'images').mkdir()
    pack=validate_public({'schema':'wmd.gemma-judge-input.v1','prompt':PROMPT,'prompt_sha256':PROMPT_SHA,'cases':[cases[i] for i in indices]})
    for c in pack['cases']:
        for v in c['views']:
            for d in v:
                p=dest/'images'/d['file']
                if not p.exists():shutil.copy2(store/d['file'],p)
    write(dest/'pack.json',pack);stages[stage]={'pack_sha256':sha256_file(dest/'pack.json'),'requests':len(indices)}
    private_stages[stage]=[keys[i] for i in indices]
for o in (210,211,212,213):
    old=ROOT/f'outputs/coffee_plan_interim_2026-11-09/origin{o}-geometry/prepared/e{o}-obs0096.npz'
    with np.load(old,allow_pickle=False) as z:assert all(np.array_equal(a,z[n]) for a,n in zip(actual(o,96),NAMES))
write(BASE/'private-key.json',private_stages)
write(BASE/'suite.json',{'schema':'wmd.gemma-suite.v1','stages':stages,'prompt_sha256':PROMPT_SHA,
      'protocol_sha256':sha256_file(ROOT/'configs/gemma-judge-2026-11-10.json'),
      'preprocess_report_sha256':sha256_file(BASE/'preprocess/report.json'),
      'history_contract':'Generated endpoints contain only saved0/16/32/48/64/80/96 prefix and predicted128;96 matches canonical comparison anchor.'})
print(json.dumps(stages))
