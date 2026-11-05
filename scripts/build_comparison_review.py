"""Create an offline, outcome-blinded visual review pack from a completed block."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wmd.observation_bundle import IMAGES, read_bundle
from wmd.candidate_bundle import read_candidate
from wmd.pilot_exchange import publish


def png(array):
    from PIL import Image
    buffer = io.BytesIO()
    Image.fromarray(array).save(buffer, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode()


def build(run, destination):
    import numpy as np
    specification = json.loads((run / 'run.json').read_text())
    protocol = specification['protocol']
    result = json.loads((run / 'result.json').read_text())
    if result['status'] != 'completed':
        raise ValueError('A final block record is required; incomplete blocks remain visible in outcome accounting')
    cards, keys = [], []
    for origin, record in result['origins'].items():
        current, manifest = read_bundle(run / 'observations' / record['anchor']['observation'])
        current_images = [png(np.flipud(current[k])) for k in IMAGES]
        for seed in protocol['candidate_seeds']:
            proposal = record['proposals'][str(seed)]
            arrays, _ = read_candidate(run / 'candidates' / proposal['candidate'], manifest['digest'])
            futures = [('predicted', None, [arrays[k] for k in ['future_image', 'future_image2', 'future_wrist_image']])]
            for branch in result['branches']:
                if (str(branch['origin']) == origin and branch['candidate_seed'] == seed and
                        not branch['technical_duplicate'] and branch['valid_start'] and branch['nominal32_image_available']):
                    actual, _ = read_bundle(run / 'observations' / branch['nominal_receipt']['observation'])
                    futures.append(('actual', branch['continuation_seed'], [np.flipud(actual[k]) for k in IMAGES]))
            for source, stream, future in futures:
                cards.append({'instruction': manifest['instruction'], 'current': current_images,
                              'future': [png(a) for a in future]})
                keys.append({'origin': int(origin), 'candidate_seed': seed, 'source': source, 'continuation_seed': stream})
    order = list(range(len(cards)))
    random.Random(protocol['review_shuffle_seed']).shuffle(order)
    public, private = [], {}
    for index, old in enumerate(order):
        identity = f'item{index + 1:04d}'
        public.append({'id': identity, **cards[old]})
        private[identity] = keys[old]
    payload = json.dumps(public, sort_keys=True, separators=(',', ':'))
    pack_hash = hashlib.sha256(payload.encode()).hexdigest()
    destination.mkdir(parents=True, exist_ok=False)
    # This file is for the analyst only; it is never embedded in the review UI.
    publish(destination / 'private-key.json', {'pack_sha256': pack_hash, 'items': private,
                                              'run': str(run), 'protocol_sha256': specification['protocol_sha256']})
    document = TEMPLATE.replace('__HASH__', pack_hash).replace('__CARDS__', payload.replace('<', '\\u003c'))
    (destination / 'review.html').write_text(document)
    return {'items': len(public), 'pack_sha256': pack_hash, 'review': str(destination / 'review.html'),
            'withhold_from_judge': str(destination / 'private-key.json')}


TEMPLATE = r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Future review</title>
<style>body{font:17px system-ui;max-width:1080px;margin:30px auto;padding:0 20px;background:#f6f7f9;color:#192431}button,select,input{font:inherit;padding:9px;margin:5px}img{width:100%;image-rendering:auto}.views{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}article{background:white;padding:20px;border-radius:12px}label{display:block;margin:14px 0}.camera{text-align:center;font-size:14px;color:#546273}p{line-height:1.5}#status{font-weight:600}</style>
<h1>Judge the possible future</h1><p>Given the instruction and current pictures, how promising is this future for eventually completing the task? The robot can keep acting after this short movement, up to the same fixed task limit. An unfinished task can still show useful progress.</p>
<p>Use the same scale throughout: 0 very unlikely, 1 unlikely, 2 uncertain, 3 likely, 4 very likely. Choose “Cannot tell from these pictures” when the views do not support a judgment. Assess each item independently. Outcomes and the model's own scores are hidden.</p>
<label>Your reviewer name or identifier <input id="judge" autocomplete="off"></label><p id="status"></p>
<article><h2 id="instruction"></h2><p>Current views</p><div id="current" class="views"></div><p>Future views</p><div id="future" class="views"></div>
<label>Your judgment <select id="score"><option value="">Choose…</option><option value="0">0 — Very unlikely</option><option value="1">1 — Unlikely</option><option value="2">2 — Uncertain</option><option value="3">3 — Likely</option><option value="4">4 — Very likely</option><option value="abstain">Cannot tell from these pictures</option></select></label>
<label>What influenced your judgment? (optional) <input id="reason" size="60" maxlength="600"></label></article>
<button id="previous">Previous</button><button id="next">Next</button><button id="save">Download judgments</button>
<p>Download your judgments before closing. Keep the same rubric for every item.</p>
<script>const cards=__CARDS__,hash="__HASH__",answers={};let position=0;
function save(){answers[cards[position].id]={score:document.querySelector('#score').value,reason:document.querySelector('#reason').value};}
function show(){let c=cards[position],a=answers[c.id]||{};document.querySelector('#instruction').textContent=c.instruction;
for(let source of ['current','future']){let box=document.querySelector('#'+source);box.replaceChildren();c[source].forEach((src,i)=>{let d=document.createElement('div'),img=document.createElement('img'),label=document.createElement('div');img.src=src;img.alt=['Left camera','Right camera','Wrist camera'][i];label.textContent=img.alt;label.className='camera';d.append(img,label);box.append(d);});}
document.querySelector('#score').value=a.score||'';document.querySelector('#reason').value=a.reason||'';document.querySelector('#status').textContent='Item '+(position+1)+' of '+cards.length;document.querySelector('#previous').disabled=position===0;document.querySelector('#next').disabled=position===cards.length-1;}
document.querySelector('#previous').onclick=()=>{save();position--;show();};document.querySelector('#next').onclick=()=>{save();position++;show();};
document.querySelector('#save').onclick=()=>{save();let judge=document.querySelector('#judge').value.trim();if(!judge){alert('Enter a reviewer identifier first.');return;}let rows={};for(let c of cards){let a=answers[c.id]||{};rows[c.id]={score:['0','1','2','3','4'].includes(a.score)?Number(a.score):null,abstain:a.score==='abstain',reason:a.reason||''};}let data={schema_version:'wmd.visual-review.v1',pack_sha256:hash,judge_id:judge,answers:rows};let url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'})),link=document.createElement('a');link.href=url;link.download='future-judgments.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};show();</script></html>'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(build(args.run, args.output)))


if __name__ == '__main__':
    main()
