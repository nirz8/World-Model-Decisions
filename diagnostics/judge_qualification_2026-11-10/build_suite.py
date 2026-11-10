"""Select saved frames or publish opaque, canonical-geometry judge partitions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.judge_qualification import PROMPT, PROMPT_SHA, digest, reference, validate_public

NAMES = ['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image']
OUT = ROOT/'outputs/judge_qualification_2026-11-10'
CONFIG = ROOT/'configs/judge-qualification-2026-11-10.json'

def read(path):
    return json.loads(path.read_text())

def lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]

def write(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')

def select():
    config = read(CONFIG)
    OUT.mkdir(parents=True, exist_ok=True)
    prep = OUT/'preprocess-input'
    (prep/'observations').mkdir(parents=True)
    source = ROOT/'outputs/coffee_followup_2026-11-09/coffee-01/mirror'
    comparison = ROOT/'outputs/coffee_plan_followup_2026-11-09/grasp-01/mirror'
    assert sha256_file(source/'coffee-01/result.json') == config['source_result_sha256']
    inventory, cases, heights = {}, [], {}

    def obs(path):
        h = sha256_file(path/'observation.npz')
        if h not in inventory:
            dest = prep/'observations'/h
            dest.mkdir()
            shutil.copyfile(path/'observation.npz', dest/'observation.npz')
            inventory[h] = h
        return h

    for row in read(source/'coffee-01/result.json')['episodes']:
        origin = row['environment_seed']
        episode = read(source/'artifacts'/row['sim_job']/'episode.json')
        trace = lines(source/'artifacts'/row['sim_job']/'task-trace.jsonl')
        by_action = {t['episode_action_index']:t for t in trace}
        height = trace[0]['object_position'][2]
        heights[origin] = height
        boundaries = {0:f'e{origin}-obs0000'}
        boundaries.update({c['total_actions']:c['observation'] for c in episode['chunks']})
        lift = [n for n in sorted(boundaries) if reference(by_action[n],height)['clear_lift_near_hand'] == 'yes']
        placement = [n for n in sorted(boundaries) if by_action[n]['target_xy_distance'] < .04
                     and by_action[n]['target_abs_z_distance'] < .10
                     and by_action[n]['gripper_object_distance'] <= .25
                     and not by_action[n]['native_success']]
        selections = [('initial',0,False), ('lift',lift[0] if lift else 128,not bool(lift)),
                      ('placement',placement[0] if placement else 240,not bool(placement)),
                      ('terminal',row['actions'],False)]
        anchor = obs(source/'coffee-01/observations'/boundaries[0])
        for name,n,fallback in selections:
            cases.append({'source_key':f'{origin}-{name}','origin':origin,'kind':'base','panel':'episode',
                          'action':n,'fallback':fallback,'anchor':anchor,
                          'target':obs(source/'coffee-01/observations'/boundaries[n]),
                          'reference':reference(by_action[n],height)})
    comp = read(comparison/'grasp-01/result.json')
    for row in comp['branches']:
        if row['arm'] != 'full32' or row['repeat'] != 0:
            continue
        origin = row['origin']
        trace = lines(comparison/'artifacts'/row['sim_job']/'task-trace.jsonl')
        t = next(t for t in trace if t['episode_action_index'] == 128)
        anchor_name = comp['origins'][str(origin)]['anchor_observation']
        cases.append({'source_key':f'{origin}-regression{row["candidate_seed"]}','origin':origin,
                      'kind':'base','panel':'regression','action':128,'fallback':False,
                      'anchor':obs(comparison/'grasp-01/observations'/anchor_name),
                      'target':obs(comparison/'grasp-01/observations'/row['nominal32_receipt']['observation']),
                      'reference':reference(t,heights[origin])})
    assert len(cases) == 44
    write(prep/'spec.json', {'observations':inventory})
    write(OUT/'private-selection.json', {'protocol_sha256':sha256_file(CONFIG),'cases':cases,
                                       'source_result_sha256':config['source_result_sha256'],
                                       'comparison_result_sha256':sha256_file(comparison/'grasp-01/result.json')})
    print(json.dumps({'cases':len(cases),'unique_observations':len(inventory)}))

def publish():
    import numpy as np
    from PIL import Image
    config = read(CONFIG)
    selection = read(OUT/'private-selection.json')
    assert selection['protocol_sha256'] == sha256_file(CONFIG)
    prepared = OUT/'preprocess'
    report = read(prepared/'report.json')
    store = OUT/'image-store'
    store.mkdir()

    def png(array):
        import io, hashlib
        stream = io.BytesIO()
        Image.fromarray(array).save(stream, format='PNG')
        data = stream.getvalue(); h = hashlib.sha256(data).hexdigest()
        path = store/(h+'.png')
        if not path.exists(): path.write_bytes(data)
        return {'file':path.name,'sha256':h}

    cache = {}
    for h in {c[k] for c in selection['cases'] for k in ('anchor','target')}:
        path = prepared/(h+'.npz')
        assert sha256_file(path) == report['files'][path.name]['sha256']
        assert report['files'][path.name]['source_npz_sha256'] == h
        with np.load(path,allow_pickle=False) as z:
            cache[h] = [png(z[k]) for k in NAMES]
    black = [png(np.zeros((224,224,3), dtype=np.uint8))]*3
    public, private = {}, {}
    def identifier(key): return digest(['judge-qualification-v1',key])[:24]
    for split in ('development','locked'):
        bases = [dict(c) for c in selection['cases'] if c['origin'] in config[split+'_origins']]
        assert len(bases) == 22
        items, keys = [], []
        for c in bases:
            c['id'] = identifier(c['source_key'])
            keys.append(c)
            items.append({'id':c['id'],'anchor':cache[c['anchor']],'target':cache[c['target']]})
        for i in range(2):
            name = f'{split}-blank{i}'; cid = identifier(name)
            keys.append({'id':cid,'source_key':name,'kind':'blank','origin':None,
                         'reference':dict.fromkeys(('clear_lift_near_hand','task_complete_now'),'unclear')})
            items.append({'id':cid,'anchor':black,'target':black})
        for i,c in enumerate(sorted([k for k in keys if k.get('panel') == 'episode'],key=lambda c:c['source_key'])[:4]):
            name = f'{split}-repeat{i}'; cid=identifier(name)
            keys.append({'id':cid,'source_key':name,'kind':'repeat','origin':c['origin'],
                         'repeat_of':c['id'],'reference':c['reference']})
            original = next(x for x in items if x['id'] == c['id'])
            items.append(dict(original,id=cid))
        assert len(items) == 28
        public[split] = items
        private[split] = keys
    sanity_ids = [identifier(k) for k in config['sanity_cases']]
    stages = {'sanity':[next(i for i in public['development'] if i['id'] == cid) for cid in sanity_ids],
              'development':[i for i in public['development'] if i['id'] not in sanity_ids],
              'locked':public['locked']}
    stage_keys = {}
    for stage, items in stages.items():
        path = OUT/(stage+'-input'); (path/'images').mkdir(parents=True)
        pack = {'schema':'wmd.state-judge-input.v1','prompt':PROMPT,'prompt_sha256':PROMPT_SHA,
                'cases':items if stage == 'sanity' else sorted(items,key=lambda c:c['id'])}
        validate_public(pack)
        for item in items:
            for im in item['anchor']+item['target']:
                shutil.copyfile(store/im['file'],path/'images'/im['file'])
        write(path/'pack.json',pack)
        allkeys = private['locked' if stage == 'locked' else 'development']
        stage_keys[stage] = [k for k in allkeys if k['id'] in {i['id'] for i in items}]
    write(OUT/'private-key.json',{'splits':private,'stages':stage_keys})
    report_out = {'schema':'wmd.judge-suite.v1','protocol_sha256':sha256_file(CONFIG),
                  'prompt_sha256':PROMPT_SHA,'private_selection_sha256':sha256_file(OUT/'private-selection.json'),
                  'preprocess_report_sha256':sha256_file(prepared/'report.json'),
                  'packs':{s:{'requests':len(v),'sha256':sha256_file(OUT/(s+'-input/pack.json'))} for s,v in stages.items()},
                  'reference_counts':{s:{f:dict(Counter(str(k['reference'][f]) for k in keys if k['kind']=='base'))
                                         for f in ('clear_lift_near_hand','task_complete_now')}
                                      for s,keys in private.items()},'independent_origin_count':8}
    write(OUT/'suite.json',report_out)
    print(json.dumps(report_out,indent=2))

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('mode',choices=['select','publish']);a=p.parse_args()
    {'select':select,'publish':publish}[a.mode]()
