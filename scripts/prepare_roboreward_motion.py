"""Prepare sparse clips from saved data; private provenance never enters packs."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.roboreward_motion import PROMPT, PROMPT_SHA, validate_public

BASE = ROOT/'outputs/roboreward_motion_2026-11-10'
EP = ROOT/'outputs/coffee_followup_2026-11-09/coffee-01/mirror/coffee-01'
OLD = ROOT/'outputs/roboreward_2026-11-10'
NAMES = ['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
SELECTION = {210:[0,80,96],211:[80,96],212:[0,80,96,128,144,176,208,224,242],
             213:[80,96],214:[224,240,250]}

def write(path, value):
    with path.open('x') as f:
        json.dump(value,f,indent=2);f.write('\n')

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('stage',choices=['collect','pack'])
a = p.parse_args()
if a.stage == 'collect':
    BASE.mkdir()
    incoming = BASE/'preprocess-input';incoming.mkdir()
    (incoming/'observations').mkdir()
    inventory, spec = {}, {'observations':{}}
    for origin, actions in SELECTION.items():
        for action in actions:
            raw = EP/'observations'/f'e{origin}-obs{action:04d}'/'observation.npz'
            digest = sha256_file(raw)
            dest = incoming/'observations'/digest;dest.mkdir(exist_ok=True)
            shutil.copy2(raw,dest/'observation.npz')
            spec['observations'][digest] = digest
            inventory[f'{origin}:{action}'] = {'raw':str(raw.relative_to(ROOT)),'sha256':digest}
    write(incoming/'spec.json',spec)
    write(BASE/'source-inventory.json',inventory)
    print(json.dumps({'observations':len(spec['observations']),'output':str(BASE)}))
    sys.exit(0)

inventory = json.loads((BASE/'source-inventory.json').read_text())
report = json.loads((BASE/'preprocess/report.json').read_text())
old_report = json.loads((ROOT/'outputs/judge_qualification_2026-11-10/preprocess/report.json').read_text())
assert report['source_functions_sha256'] == old_report['source_functions_sha256']
source_log = []
def actual(origin,action):
    key = f'{origin}:{action}';row = inventory[key]
    path = BASE/'preprocess'/(row['sha256']+'.npz')
    assert sha256_file(path) == report['files'][path.name]['sha256']
    with np.load(path,allow_pickle=False) as z:
        return [z[k].copy() for k in NAMES]

# Reuse exact already-reviewed endpoint PNGs, independent of private outcomes.
old_dev = json.loads((OLD/'development-input/pack.json').read_text())
old_plans = json.loads((OLD/'plans-input/pack.json').read_text())
old_keys = json.loads((OLD/'private-key.json').read_text())
lookup = {}
for stage, pack in [('development',old_dev),('plans',old_plans)]:
    byid = {c['id']:c for c in pack['cases']}
    for k in old_keys[stage]:
        if k['id'] in byid:
            lookup[k['source_key']] = (stage,byid[k['id']]['target'])
def endpoint(source):
    stage, descriptors = lookup[source]
    images = []
    for d in descriptors:
        path = OLD/(stage+'-input')/'images'/d['file']
        assert sha256_file(path) == d['sha256']
        images.append(np.asarray(Image.open(path).convert('RGB')))
    return images

stages, keys = {}, {}
def build(stage, specs):
    dest = BASE/(stage+'-input');dest.mkdir();(dest/'images').mkdir()
    cases, private = [], []
    def image(array):
        assert array.shape == (224,224,3) and array.dtype == np.uint8
        b = io.BytesIO();Image.fromarray(array).save(b,format='PNG')
        raw = b.getvalue();digest=hashlib.sha256(raw).hexdigest()
        path=dest/'images'/(digest+'.png')
        if not path.exists():path.write_bytes(raw)
        return {'file':path.name,'sha256':digest}
    for source, origin, history, target, indices, kind, reference in specs:
        cid = hashlib.sha256(('motion-v1:'+stage+':'+source).encode()).hexdigest()[:24]
        frames = [actual(origin,x) for x in history] + [target,target]
        case = {'id':cid,'views':[[image(frame[v]) for frame in frames] for v in range(3)],
                'frame_indices':indices,'fps':20.0}
        cases.append(case)
        private.append({'id':cid,'source':source,'origin':origin,'history_actions':history,
                        'kind':kind,'reference':reference})
    if stage == 'controls':
        private[-1]['repeat_of'] = private[1]['id']
        assert cases[-1]['views'] == cases[1]['views']
    pack = validate_public({'schema':'wmd.roboreward-motion-input.v1','prompt':PROMPT,
                            'prompt_sha256':PROMPT_SHA,'cases':cases})
    write(dest/'pack.json',pack)
    stages[stage] = {'pack_sha256':sha256_file(dest/'pack.json'),'requests':len(cases)}
    keys[stage] = private
    return pack

controls = [
 ('counter210',210,[0,0],endpoint('210-initial'),[0,0,0,0],'real','not_picked_up'),
 ('held212-195',212,[80,96],endpoint('212-regression195'),[0,16,48,48],'real','held_moving'),
 ('held212-196',212,[80,96],endpoint('212-regression196'),[0,16,48,48],'real','held_moving'),
 ('positioned212',212,[128,144],endpoint('212-placement'),[0,16,48,48],'real','positioned_held'),
 ('released212',212,[208,224],endpoint('212-terminal'),[0,16,34,34],'real','released'),
 ('released214-tilted',214,[224,240],endpoint('214-terminal'),[0,16,26,26],'real','released'),
 ('swap212-counter',212,[80,96],actual(212,0),[0,16,48,48],'swap','not_picked_up'),
 ('swap212-released',212,[80,96],endpoint('212-terminal'),[0,16,48,48],'swap','released'),
 ('missing212',212,[80,96],[np.zeros((224,224,3),np.uint8)]*3,[0,16,48,48],'missing','unclear'),
 ('repeat-held212-195',212,[80,96],endpoint('212-regression195'),[0,16,48,48],'repeat','held_moving')]
build('controls',controls)
specs=[]
for k in old_keys['plans']:
    specs.append((k['source_key'],k['origin'],[80,96],endpoint(k['source_key']),[0,16,48,48],
                  'plan',None))
plans = build('plans',specs)
for origin in (210,211,212,213):
    rows=[c for c,k in zip(plans['cases'],keys['plans']) if k['origin']==origin]
    assert len(rows)==6 and all([v[:2] for v in c['views']]==[v[:2] for v in rows[0]['views']] for c in rows)
    prepared = ROOT/f'outputs/coffee_plan_interim_2026-11-09/origin{origin}-geometry/prepared/e{origin}-obs0096.npz'
    with np.load(prepared,allow_pickle=False) as z:
        assert all(np.array_equal(x,z[n]) for x,n in zip(actual(origin,96),NAMES))
write(BASE/'private-key.json',keys)
write(BASE/'suite.json',{'schema':'wmd.roboreward-motion-suite.v1','prompt_sha256':PROMPT_SHA,
      'stages':stages,'protocol_sha256':sha256_file(ROOT/'configs/roboreward-motion-2026-11-10.json'),
      'source_inventory_sha256':sha256_file(BASE/'source-inventory.json'),
      'preprocess_report_sha256':sha256_file(BASE/'preprocess/report.json'),
      'history_equality':'All six cases/origin share exact80/96 PNGs;96 equals canonical comparison anchor.',
      'human_reviews':[sha256_file(ROOT/'diagnostics/judge_qualification_2026-11-10/evidence/human-review.json'),
                       sha256_file(OLD/'human-review.json')]})
print(json.dumps(stages))
