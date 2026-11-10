"""Self-contained human visibility review; hides model answers and simulator labels."""
import base64
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
base=ROOT/'outputs/judge_qualification_2026-11-10'
pack=json.loads((base/'sanity-input/pack.json').read_text())
cards=[]
for i,case in enumerate(pack['cases'],1):
    groups=[]
    for field in ('anchor','target'):
        images=[]
        for view,item in zip(('Left view','Right view','Wrist view'),case[field]):
            data=base64.b64encode((base/'sanity-input/images'/item['file']).read_bytes()).decode()
            images.append(f'<figure><img alt="{view}" src="data:image/png;base64,{data}"><figcaption>{view}</figcaption></figure>')
        groups.append(f'<h3>{"Earlier images" if field=="anchor" else "Images to judge now"}</h3><div class="views">'+''.join(images)+'</div>')
    questions=[]
    for feature,label in [('clear_lift_near_hand','Is the mug clearly lifted off the counter near the robot hand?'),
                           ('task_complete_now','Is the mug under the dispenser with the hand clearly withdrawn?')]:
        questions.append(f'<fieldset><legend>{label}</legend>'+''.join(
            f'<label><input type="radio" name="{case["id"]}_{feature}" value="{v}">{v.title()}</label>'
            for v in ('yes','no','unclear'))+'</fieldset>')
    cards.append(f'<section data-id="{case["id"]}"><h2>Case {i}</h2>'+''.join(groups+questions)+
                 '<label>Optional note <input class="note" type="text" maxlength="400"></label></section>')
page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Can these pictures answer the questions?</title>
<style>body{font:18px system-ui;max-width:1000px;margin:30px auto;padding:20px;background:#fafafa;color:#17212b}
section{background:white;border:1px solid #ccc;border-radius:10px;padding:20px;margin:30px 0}.views{display:flex;gap:10px}
figure{margin:0;flex:1;min-width:0}img{width:100%;image-rendering:auto}figcaption{font-size:14px}h3{font-size:18px}
fieldset{margin:16px 0}label{margin-right:24px;display:inline-block;padding:8px}input[type=radio]{margin-right:8px}
button{font:inherit;padding:14px;background:#174e72;color:white;border:0;border-radius:8px}.note{width:80%}
@media(max-width:600px){body{padding:8px}.views{gap:3px}section{padding:10px}}</style>
<h1>Can these pictures answer the questions?</h1>
<p>The task is to put the mug under the coffee machine dispenser and move the hand away.
Each case has three earlier views and three views to judge now. Look only at the pictures.
Choose <b>Unclear</b> when you cannot tell; guessing does not help. A mug held close to its destination
does not count as completed placement. We are testing whether the pictures support these questions.</p>
<p>This review hides the model answers and simulator records. Nothing is sent online.
At the end, save your answers as a JSON file.</p><main>''' + ''.join(cards) + '''</main>
<button id="save">Save review answers</button><p id="status" role="status"></p><script>
const features=['clear_lift_near_hand','task_complete_now'];
document.getElementById('save').onclick=()=>{
 const answers={};let missing=0;
 document.querySelectorAll('section').forEach(s=>{
  let row={};for(const f of features){const x=s.querySelector('input[name="'+s.dataset.id+'_'+f+'"]:checked');
    row[f]=x?x.value:null;if(!x)missing++;}row.note=s.querySelector('.note').value;answers[s.dataset.id]=row;});
 if(missing){document.getElementById('status').textContent='Please answer every question; Unclear is an acceptable answer.';return;}
 const result={schema:'wmd.human-state-review.v1',pack_sha256:PACKSHA,reviewer:'user',
   simulator_labels_shown:false,model_answers_shown:false,answers,created_at:new Date().toISOString()};
 const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));
 const a=document.createElement('a');a.href=url;a.download='judge-visibility-review.json';a.click();
 setTimeout(()=>URL.revokeObjectURL(url),1000);document.getElementById('status').textContent='Review saved.';
};</script></html>'''
from hashlib import sha256
page=page.replace('PACKSHA',json.dumps(sha256((base/'sanity-input/pack.json').read_bytes()).hexdigest()))
with (base/'human-visibility-review.html').open('x') as f:f.write(page)
print(base/'human-visibility-review.html')
