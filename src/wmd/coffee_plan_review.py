"""Anonymous observable-event review, separated from native task-outcome labels."""
import hashlib
import json
from pathlib import Path
import random

from .assets import sha256_file
from .coffee_plans import CANDIDATES, ORIGINS
from .core import digest
from .pilot_exchange import publish

RUBRIC=(
    'Top row: three current views. Bottom row: three future views, left/right/wrist. '
    'The nominal future follows32 commands from this same current state. '
    'Judge only the visible short-term mug state: carried, left, or unclear. '
    'carried: the future visibly shows the mug off the counter and with the gripper. '
    'left: the future visibly shows the mug remaining on the counter away from the dispenser. '
    'unclear: occlusion, blur, inconsistent views, or another stage prevents this distinction. '
    'Abstain rather than guess contact or eventual success. A plausible picture is not proof of a grasp. '
    'Use the same rule for generated and actual pictures. Do not predict the final task outcome.'
)


def answer(value):
    if (not isinstance(value,dict) or set(value)!={'label','reason'} or
            value['label'] not in {'carried','left','unclear'} or not isinstance(value['reason'],str) or len(value['reason'])>800):
        raise ValueError('One carried/left/unclear label and short reason required')
    return value


def validate_public(pack,review):
    if (set(pack)!={'schema_version','rubric','items','digest'} or pack['schema_version']!='wmd.coffee-event-review.v1' or
            pack['rubric']!=RUBRIC or digest({k:v for k,v in pack.items() if k!='digest'})!=pack['digest'] or
            not 0<len(pack['items'])<=24 or len({i['id'] for i in pack['items']})!=len(pack['items'])):
        raise ValueError('Public pack identity changed')
    for item in pack['items']:
        if set(item)!={'id','instruction','image','sha256'} or item['image']!=item['id']+'.png':
            raise ValueError('Unexpected/private review fields')
        path=review/item['image']
        if path.is_symlink() or not path.resolve().is_relative_to(review.resolve()) or sha256_file(path)!=item['sha256']:
            raise ValueError('Public picture identity changed')


def build(mirror,run_id,destination):
    import numpy as np
    from PIL import Image,ImageDraw
    from .candidate_bundle import read_candidate
    from .observation_bundle import IMAGES,read_bundle
    run=mirror/run_id; result=json.loads((run/'result.json').read_text())
    if result['status']!='completed':raise ValueError('Completed allocation required')
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=False)
    cards=[]
    for o in ORIGINS:
        record=result['origins'][str(o)]
        current,m=read_bundle(run/'observations'/record['anchor_observation'])
        current_images=[np.flipud(current[k]) for k in IMAGES]
        for c in CANDIDATES:
            proposal=record['proposals'][str(c)]
            arrays,_=read_candidate(run/'candidates'/proposal['candidate'],m['digest'])
            futures=[('predicted',[arrays[k] for k in ['future_image','future_image2','future_wrist_image']])]
            row=next(r for r in result['branches'] if r['origin']==o and r['arm']=='full32' and r['candidate_seed']==c and r['repeat']==0)
            if row['valid_start'] and row['nominal32_receipt'] is not None:
                actual,_=read_bundle(run/'observations'/row['nominal32_receipt']['observation'])
                futures.append(('actual',[np.flipud(actual[k]) for k in IMAGES]))
            for source,future in futures:cards.append((o,c,source,current_images,future))
    random.Random(47621).shuffle(cards)
    public=[];private={}
    for i,(o,c,source,current,future) in enumerate(cards,1):
        identity=f'item{i:04d}';path=destination/(identity+'.png')
        im=Image.new('RGB',(672,508),'white');draw=ImageDraw.Draw(im)
        draw.text((8,5),identity+'   CURRENT: left / right / wrist',fill='black')
        draw.text((8,258),'FUTURE: left / right / wrist   (nominal +32 commands)',fill='black')
        for j,image in enumerate(current):im.paste(Image.fromarray(image),(224*j,28))
        for j,image in enumerate(future):im.paste(Image.fromarray(image),(224*j,284))
        im.save(path)
        public.append({'id':identity,'instruction':'pick the mug from the counter and place it under the coffee machine dispenser',
                       'image':path.name,'sha256':sha256_file(path)})
        private[identity]={'origin':o,'candidate_seed':c,'source':source,'actual_repeat':0 if source=='actual' else None}
    pack={'schema_version':'wmd.coffee-event-review.v1','rubric':RUBRIC,'items':public}
    pack['digest']=digest(pack);publish(destination/'public-pack.json',pack)
    publish(destination/'private-key.json',{'pack_sha256':pack['digest'],'items':private})
    payload=json.dumps(pack).replace('<','\\u003c')
    html='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Mug future review</title>
<style>body{font:17px system-ui;max-width:850px;margin:30px auto;line-height:1.5}img{max-width:100%}button,select,input{font:inherit;padding:8px;margin:5px}#reason{width:80%}</style>
<h1>Mug future review</h1><p id="rubric"></p><p>Assess only visible carrying or a mug left behind. New terminal outcomes, model scores and simulator measurements are withheld. You may recognize baseline scenes; record this as exploratory review.</p>
<p id="position"></p><img id="picture"><p><select id="label"><option value="">Choose…</option><option value="carried">Mug visibly carried off counter</option><option value="left">Mug visibly left on counter</option><option value="unclear">Cannot tell / other stage</option></select></p>
<p><input id="reason" maxlength="800" placeholder="What can you see?"></p><button id="previous">Previous</button><button id="next">Next</button><button id="download">Download judgments</button>
<script>const pack=PAYLOAD,answers={};let position=0;
document.querySelector('#rubric').textContent=pack.rubric;
function save(){let l=document.querySelector('#label').value;if(l)answers[pack.items[position].id]={label:l,reason:document.querySelector('#reason').value};}
function show(){let x=pack.items[position],a=answers[x.id]||{};document.querySelector('#position').textContent=`${position+1}/${pack.items.length} ${x.id}`;document.querySelector('#picture').src=x.image;document.querySelector('#label').value=a.label||'';document.querySelector('#reason').value=a.reason||'';}
document.querySelector('#previous').onclick=()=>{save();position=Math.max(0,position-1);show();};document.querySelector('#next').onclick=()=>{save();position=Math.min(pack.items.length-1,position+1);show();};
document.querySelector('#download').onclick=()=>{save();let reviewer=prompt('Reviewer identifier');if(!reviewer)return;let blob=new Blob([JSON.stringify({schema_version:'wmd.coffee-event-judgments.v1',pack_sha256:pack.digest,reviewer,items:answers},null,2)],{type:'application/json'}),a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='mug-future-judgments.json';a.click();URL.revokeObjectURL(a.href);};show();</script></html>'''
    (destination/'review.html').write_text(html.replace('PAYLOAD',payload))
    return {'items':len(public),'pack_sha256':pack['digest'],'review':str(destination/'review.html'),
            'public_pack':str(destination/'public-pack.json'),'withhold_from_judge':str(destination/'private-key.json')}


def analyze(mirror,run_id,review,judgments):
    """Unlock labels only after the complete judgment file is saved."""
    public=json.loads((review/'public-pack.json').read_text()); key=json.loads((review/'private-key.json').read_text())
    validate_public(public,review)
    if (judgments['pack_sha256']!=public['digest'] or key['pack_sha256']!=public['digest'] or
            set(judgments['items'])!={i['id'] for i in public['items']}):
        raise ValueError('Incomplete or wrong-pack judgments')
    scores={};labels={}
    for identity,value in judgments['items'].items():
        answer(value); k=key['items'][identity]; address=(k['origin'],k['candidate_seed'],k['source'])
        scores[address]={'carried':1,'left':0,'unclear':None}[value['label']];labels[address]=value['label']
    result=json.loads((mirror/run_id/'result.json').read_text()); out=[]
    for o in ORIGINS:
        source_result=result['summary']['origins'][str(o)]
        for source in ['predicted','actual']:
            values={c:scores.get((o,c,source)) for c in CANDIDATES};resolved=all(v is not None for v in values.values())
            winner=max(CANDIDATES,key=lambda c:values[c]) if resolved else 195
            means=source_result.get('candidate_means',{})
            out.append({'origin':o,'source':source,'visible_event_scores':values,'resolved':resolved,
                        'selected_candidate':winner,'uses_first_plan_fallback':not resolved,
                        'selected_observed_success_mean':means.get(str(winner),means.get(winner)),
                        'scope':'exploratory observable-event proxy, not a calibrated terminal success score'})
    disagreements=[]
    for o in ORIGINS:
        for c in CANDIDATES:
            p,a=labels.get((o,c,'predicted')),labels.get((o,c,'actual'))
            disagreements.append({'origin':o,'candidate_seed':c,'predicted':p,'actual':a,
                                  'comparable':p not in {None,'unclear'} and a not in {None,'unclear'},
                                  'different':p!=a if p not in {None,'unclear'} and a not in {None,'unclear'} else None})
    return {'judgments_complete':True,'reviewer':judgments['reviewer'],'decisions':out,'paired_event_labels':disagreements,
            'known_original_baseline_familiarity':True,'independent_blind_review_claimed':False}
