"""Reuse already-canonical saved RGB; no simulator or new observation processing."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.roboreward import PROMPT,PROMPT_SHA,validate_public

old=ROOT/'outputs/judge_qualification_2026-11-10'
base=ROOT/'outputs/roboreward_2026-11-10';base.mkdir()
store=base/'image-store';store.mkdir()
config=ROOT/'configs/roboreward-2026-11-10.json'
private=json.loads((old/'private-key.json').read_text())
keys={k['source_key']:k for v in private['splits'].values() for k in v}
cards={}
for stage in ('sanity','development','locked'):
    cards.update({c['id']:c for c in json.loads((old/(stage+'-input/pack.json')).read_text())['cases']})

def read(path):return json.loads(path.read_text())
def write(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def cid(key):return hashlib.sha256(('roboreward-v1-'+key).encode()).hexdigest()[:24]
def from_old(key):
    card=cards[keys[key]['id']]
    for im in card['target']:
        source=old/'image-store'/im['file']
        assert sha256_file(source)==im['sha256']
        if not (store/im['file']).exists():shutil.copyfile(source,store/im['file'])
    return {'id':cid(key),'target':card['target']}
def png(array):
    stream=io.BytesIO();Image.fromarray(array).save(stream,format='PNG');data=stream.getvalue()
    h=hashlib.sha256(data).hexdigest();path=store/(h+'.png')
    if not path.exists():path.write_bytes(data)
    return {'file':path.name,'sha256':h}
def generated(origin,seed):
    source=ROOT/'outputs/coffee_plan_followup_2026-11-09/grasp-01/mirror/grasp-01/candidates'/f'e{origin}-plan{seed}'
    manifest=read(source/'manifest.json')
    assert sha256_file(source/'candidate.npz')==manifest['sha256']
    with np.load(source/'candidate.npz',allow_pickle=False) as z:
        target=[png(z[k]) for k in ('future_image','future_image2','future_wrist_image')]
    return {'id':cid(f'predicted-{origin}-{seed}'),'target':target}

dev_refs={'210-initial':'not_picked_up','212-lift':None,'212-placement':'positioned_held',
          '212-terminal':'released','214-lift':None,'214-terminal':'released',
          'development-blank0':None,'development-repeat0':'not_picked_up'}
stages={s:[] for s in ('development','test','plans')};labels={s:[] for s in stages}
for key,ref in dev_refs.items():
    k=keys[key];stages['development'].append(from_old(key))
    row={'id':cid(key),'source_key':key,'origin':k['origin'],'kind':k['kind'],
         'domain':'actual' if k['kind']=='base' else 'control','reference':ref}
    if k['kind']=='repeat':row['repeat_of']=cid('210-initial')
    labels['development'].append(row)
for origin in (211,213,215,217):
    for boundary in ('initial','terminal'):
        key=f'{origin}-{boundary}';stages['test'].append(from_old(key))
        labels['test'].append({'id':cid(key),'source_key':key,'origin':origin,'kind':'base','domain':'actual',
                              'reference':'released' if boundary=='terminal' and origin in (215,217) else 'not_picked_up'})
for origin in (211,213):
    card=generated(origin,195);stages['test'].append(card)
    labels['test'].append({'id':card['id'],'source_key':f'predicted-{origin}-195','origin':origin,
                          'kind':'base','domain':'generated','reference':None,'candidate_seed':195})
black=from_old('development-blank0')['target']
stages['test'].append({'id':cid('test-blank'),'target':black})
labels['test'].append({'id':cid('test-blank'),'source_key':'test-blank','origin':None,'kind':'blank','domain':'control','reference':None})
stages['test'].append(dict(stages['test'][0],id=cid('test-repeat')))
labels['test'].append({'id':cid('test-repeat'),'source_key':'test-repeat','origin':211,
                     'kind':'repeat','domain':'control','reference':'not_picked_up','repeat_of':cid('211-initial')})
for origin in (210,211,212,213):
    for seed in (195,196,197):
        for domain in ('actual','generated'):
            key=f'{origin}-regression{seed}' if domain=='actual' else f'predicted-{origin}-{seed}'
            card=from_old(key) if domain=='actual' else generated(origin,seed)
            stages['plans'].append(card)
            labels['plans'].append({'id':card['id'],'source_key':key,'origin':origin,'kind':'base',
                                    'domain':domain,'candidate_seed':seed,'reference':None})
suite={'schema':'wmd.roboreward-suite.v1','protocol_sha256':sha256_file(config),'prompt_sha256':PROMPT_SHA,
       'prior_suite_sha256':sha256_file(old/'suite.json'),'prior_human_review_sha256':sha256_file(old/'human-review.json'),
       'reference_status':'User stage references on development; private native initial/terminal controls on test; generated content awaits separate human labels.',
       'packs':{}}
for stage,items in stages.items():
    assert len(items)==read(config)['calls_by_stage'][stage]
    folder=base/(stage+'-input');(folder/'images').mkdir(parents=True)
    pack={'schema':'wmd.roboreward-input.v1','prompt':PROMPT,'prompt_sha256':PROMPT_SHA,
          'cases':items if stage=='development' else sorted(items,key=lambda c:c['id'])}
    validate_public(pack)
    for c in items:
        for im in c['target']:shutil.copyfile(store/im['file'],folder/'images'/im['file'])
    write(folder/'pack.json',pack)
    suite['packs'][stage]={'requests':len(items),'sha256':sha256_file(folder/'pack.json')}
write(base/'private-key.json',labels);write(base/'suite.json',suite)
review_keys=['212-regression195','212-regression196','predicted-211-195','predicted-213-195','predicted-210-195','predicted-212-195']
review=[next(c for c in stages['plans'] if c['id']==cid(k)) for k in review_keys]
write(base/'review-pack.json',{'schema':'wmd.roboreward-human-pack.v1','cases':review})
write(base/'review-private-key.json',{'keys':review_keys,'case_ids':[c['id'] for c in review]})
print(json.dumps(suite,indent=2))
