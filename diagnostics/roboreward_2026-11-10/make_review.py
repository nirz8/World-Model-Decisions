"""Six brief content labels: no model output, outcomes or raw source names."""
import base64
import hashlib
import json
from pathlib import Path

base=Path(__file__).resolve().parents[2]/'outputs/roboreward_2026-11-10'
path=base/'review-pack.json';pack=json.loads(path.read_text());cards=[]
for i,c in enumerate(pack['cases'],1):
    images=''.join('<figure><img alt="'+v+'" src="data:image/png;base64,'+base64.b64encode((base/'image-store'/im['file']).read_bytes()).decode()+'"><figcaption>'+v+'</figcaption></figure>' for v,im in zip(('Left','Right','Wrist'),c['target']))
    opts=[('not_picked_up','On counter / not picked up'),('held_moving','Held or moving away from counter'),
          ('positioned_held','Under dispenser, hand still holding/touching'),('released','Under dispenser, hand released/away'),('unclear','Unclear')]
    radios=''.join(f'<label><input type="radio" name="{c["id"]}_stage" value="{value}">{text}</label>' for value,text in opts)
    tilts=''.join(f'<label><input type="radio" name="{c["id"]}_tilted" value="{v}">{v.title()}</label>' for v in ('yes','no','unclear'))
    cards.append(f'<section data-id="{c["id"]}"><h2>Case {i}</h2><div class="views">{images}</div><fieldset><legend>Visible progress now</legend>{radios}</fieldset><fieldset><legend>Is the mug visibly tilted?</legend>{tilts}</fieldset><label>Optional note <input class="note" maxlength="500"></label></section>')
html='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Six quick judge checks</title>
<style>body{font:18px system-ui;max-width:1050px;margin:25px auto;padding:15px;background:#fafafa;color:#152433}section{background:white;padding:20px;margin:25px 0;border:1px solid #ccc;border-radius:10px}.views{display:flex;gap:10px}figure{flex:1;min-width:0;margin:0}img{width:100%}figcaption{font-size:14px}fieldset{margin:15px 0}label{display:inline-block;padding:8px}button{font:inherit;padding:15px;background:#174e72;color:white;border:0;border-radius:8px}</style>
<h1>Six quick judge checks</h1><p>These are independent still-image cases, not one continuous sequence. Each row shows the same state from three cameras. Some images are generated. Judge only what the images show; do not infer a final outcome.</p>
<p>The task is to put the movable mug with a handle under the coffee machine dispenser and move the hand away. Select the visible stage, or <b>Unclear</b>. A released but tilted mug can be marked Released and Tilted: yes. We record these separately. Nothing is sent online.</p>'''+''.join(cards)+'''
<button id="save">Save six answers</button><p id="status"></p><script>
document.getElementById('save').onclick=()=>{let answers={},missing=0;document.querySelectorAll('section').forEach(s=>{let r={};for(const f of ['stage','tilted']){let e=s.querySelector('input[name="'+s.dataset.id+'_'+f+'"]:checked');r[f]=e?e.value:null;if(!e)missing++;}r.note=s.querySelector('.note').value;answers[s.dataset.id]=r;});if(missing){document.getElementById('status').textContent='Please answer each question; Unclear is valid.';return;}let result={schema:'wmd.roboreward-human-review.v1',pack_sha256:PACKSHA,model_answers_shown:false,simulator_labels_shown:false,answers,created_at:new Date().toISOString()};let url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));let a=document.createElement('a');a.href=url;a.download='roboreward-six-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);document.getElementById('status').textContent='Answers saved.';};</script></html>'''
html=html.replace('PACKSHA',json.dumps(hashlib.sha256(path.read_bytes()).hexdigest()))
with (base/'six-case-review.html').open('x') as f:f.write(html)
print(base/'six-case-review.html')
