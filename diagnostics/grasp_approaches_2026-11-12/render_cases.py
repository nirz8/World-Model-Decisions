"""Private engineering sheets; preserve raw arrays and avoid new semantic labels."""
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];base=ROOT/'outputs/grasp_approaches_2026-11-12/mirror';old=ROOT/'outputs/independent_cases_2026-11-11/mirror';out=base/'inspection';out.mkdir()
r=json.loads((base/'grasp-01/result.json').read_text());rows=r['new_branches']+r['baseline'];plans=('base','late4','side_minus','side_plus')
views=[('robot0_eye_in_hand_image','future_wrist_image','wrist'),('robot0_agentview_left_image','future_image','left'),('robot0_agentview_right_image','future_image2','right')]
def arrays(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def episode(row):return json.loads(((old if row.get('cached') else base)/'artifacts'/row['sim_job']/'episode.json').read_text())
def final(row):
    ep=episode(row);parent=old/'indep-01' if row.get('cached') else base/'grasp-01';return arrays(parent/'observations'/ep['chunks'][-1]['observation']/'observation.npz')
for origin in (218,219,220,221):
    prep=json.loads((base/f'prepare-e{origin}/completed.json').read_text());info=r['origins'][str(origin)];current=arrays(base/'grasp-01/observations'/info['anchor_observation']/'observation.npz')
    for raw,pred,view in views:
        canvas=Image.new('RGB',(896,60+4*250),'white');draw=ImageDraw.Draw(canvas);draw.text((5,5),f'{origin}, {view}: engineering inspection; representative repeat0',fill='black')
        for j,text in enumerate(('Current96 (raw upright)','Predicted128 (canonical)','Actual128 (canonical)','Final (raw upright)')):draw.text((j*224+3,30),text,fill='black')
        for i,plan in enumerate(plans):
            row=next(x for x in rows if x['origin']==origin and x['plan']==plan and x['repeat']==0);y=60+i*250
            native=sum(x['success'] for x in rows if x['origin']==origin and x['plan']==plan)
            draw.text((5,y),f'{plan}: native {native}/3; r0 actions {row["actions"]}',fill='black')
            future=arrays(base/f'prepare-e{origin}'/prep['plans'][plan]['future_files'][0]['file']);target_path=base/'preprocess/input/canonical'/f'e{origin}-{plan}.npz';target=arrays(target_path) if target_path.exists() else None
            images=[np.flipud(current[raw]),future[pred],target[raw] if target else None,np.flipud(final(row)[raw])]
            for j,image in enumerate(images):
                if image is None:draw.text((j*224+5,y+50),'Nominal target unavailable',fill='black')
                else:canvas.paste(Image.fromarray(image),(j*224,y+24))
        canvas.save(out/f'e{origin}-{view}-comparison.png')
    post_path=base/f'post-e{origin}/completed.json'
    if post_path.exists():
        post=json.loads(post_path.read_text())
        for raw,pred,view in views:
            canvas=Image.new('RGB',(896,60+4*250),'white');draw=ImageDraw.Draw(canvas)
            draw.text((5,5),f'{origin}, {view}: decoded evidence, repeat0; all columns canonical',fill='black')
            for j,label in enumerate(('Native prediction','Reencoded prediction','Encoded actual endpoint','Actual128 target')):draw.text((j*224+3,30),label,fill='black')
            for i,plan in enumerate(plans):
                y=60+i*250;draw.text((5,y),plan,fill='black')
                native=arrays(base/f'prepare-e{origin}'/prep['plans'][plan]['future_files'][0]['file'])
                conditions=[]
                for e in ('reencoded_prediction','actual_endpoint_oracle'):
                    score=next(x for x in post['scores'] if x['plan']==plan and x['evidence']==e and x['repeat']==0)
                    conditions.append(arrays(base/f'post-e{origin}'/score['evidence_file']['file']))
                target=arrays(base/'preprocess/input/canonical'/f'e{origin}-{plan}.npz')
                for j,a in enumerate([native[pred],conditions[0][pred],conditions[1][pred],target[raw]]):canvas.paste(Image.fromarray(a),(j*224,y+24))
            canvas.save(out/f'e{origin}-{view}-encoded-evidence.png')
    # All twelve final trials for this origin, including every continuation seed.
    canvas=Image.new('RGB',(2016,72+4*254),'white');draw=ImageDraw.Draw(canvas)
    draw.text((5,5),f'{origin}: all final states; upright raw views, native task labels unchanged',fill='black')
    for j,seed in enumerate((195,196,197)):
        draw.text((j*672+5,28),f'Continuation {seed}',fill='black')
        for vi,(_,_,view) in enumerate(views):draw.text((j*672+vi*224+5,49),view,fill='black')
    for i,plan in enumerate(plans):
        for repeat in range(3):
            row=next(x for x in rows if x['origin']==origin and x['plan']==plan and x['repeat']==repeat);y=72+i*254;x=repeat*672
            draw.text((x+5,y),f'{plan}, native {row["success"]}, {row["actions"]} actions',fill='black');data=final(row)
            for vi,(raw,pred,view) in enumerate(views):
                image=Image.fromarray(np.flipud(data[raw]));canvas.paste(image,(x+vi*224,y+24))
    canvas.save(out/f'e{origin}-all-finals.png')
print(json.dumps({'inspection_sheets':len(list(out.glob('*.png'))),'scope':'Engineering data integrity only; no new human/generated-image semantic labels or outcome changes.'}))
