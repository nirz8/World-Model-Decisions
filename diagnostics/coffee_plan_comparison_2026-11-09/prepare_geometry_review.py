"""Read-only canonical-geometry review; preserves the initial raw-domain cards."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_plan_review import RUBRIC,validate_public
from wmd.core import digest
from wmd.pilot_exchange import publish
from review_origin import fingerprint

REMOTE='/raid/users_data/nsassy/World-Model-Decisions'


def ssh(code):
    return subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx','python3 -B -'],
                          input=code,capture_output=True,text=True,check=True,timeout=45).stdout


def origin(o):
    import numpy as np
    from PIL import Image,ImageDraw
    raw=ROOT/'outputs/coffee_plan_interim_2026-11-09'/f'origin{o}'
    output=raw.with_name(raw.name+'-geometry');output.mkdir(exist_ok=False)
    meta=json.loads((raw/'data/metadata.json').read_text());spec={'observations':{}}
    for name in [meta['anchor'],*meta['actual'].values()]:
        spec['observations'][name]=sha256_file(raw/'data/observations'/name/'observation.npz')
    publish(output/'cpu-spec.json',spec)
    helper=ROOT/'diagnostics/coffee_plan_comparison_2026-11-09/review_preprocess_cpu.py'
    helper_name='review-preprocess-'+sha256_file(helper)[:12]+'.py'
    for local,remote in [(helper,helper_name),(output/'cpu-spec.json',f'review-spec-e{o}.json')]:
        subprocess.run(['scp','-q','-o','BatchMode=yes','-o','ConnectTimeout=10',str(local),f'lab-dgx:{REMOTE}/tmp/{remote}'],check=True,timeout=30)
    job=f'coffee-review-preprocess-e{o}-20261109-01'
    code='''from pathlib import Path
import os,sys
r=Path(REMOTE);sys.path.insert(0,str(r/'src'))
from wmd.jobs import launch
out=r/'outputs/coffee_review_processing_2026-11-09'/ORIGIN;out.mkdir(parents=True,exist_ok=False)
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[-2:])
cmd=['singularity','exec','--cleanenv','--containall','--no-home','--no-mount','hostfs,bind-paths,cwd','--net','--network','none','--pwd','/tmp',
'--bind',str(r/'containers/python/cosmos-torch270-v4')+':/opt/wmd-python:ro','--bind',str(r/'external/cosmos-policy')+':/source:ro',
'--bind',str(r/'tmp'/HELPER)+':/tool.py:ro','--bind',str(r/'tmp'/SPEC)+':/spec.json:ro',
'--bind',str(r/'outputs/coffee_plan_comparison_2026-11-09/grasp-01/observations')+':/observations:ro',
'--bind',str(out)+':/out:rw','--env','CUDA_VISIBLE_DEVICES=,OMP_NUM_THREADS=2,OPENBLAS_NUM_THREADS=2,MKL_NUM_THREADS=2,PYTHONDONTWRITEBYTECODE=1',
str(r/'containers/sif/pytorch-2.7.0-cu126.sif'),'/opt/wmd-python/bin/python','-B','/tool.py']
launch(r/'outputs/jobs',JOB,cmd,120,r,r/'scripts/run_job.py',detach=True)
'''
    for key,value in [('REMOTE',REMOTE),('ORIGIN',f'origin{o}'),('HELPER',helper_name),('SPEC',f'review-spec-e{o}.json'),('JOB',job)]:
        code=code.replace(key,repr(value))
    ssh(code)
    start=time.monotonic()
    while True:
        text=ssh("import json;from pathlib import Path;p=Path("+repr(REMOTE)+")/'outputs/jobs'/"+repr(job)+"/'result.json';print(p.read_text() if p.is_file() else json.dumps({'state':'running'}))")
        state=json.loads(text)
        if state['state']!='running':
            if state['state']!='succeeded':raise RuntimeError('CPU display preparation failed; preserve evidence and do not rerun experiment')
            break
        if time.monotonic()-start>145:raise TimeoutError('CPU preparation deadline')
        time.sleep(5)
    publish(output/'cpu-terminal.json',state)
    prepared=output/'prepared';prepared.mkdir()
    for name in ['report.json',*[n+'.npz' for n in spec['observations']]]:
        subprocess.run(['scp','-q','-o','BatchMode=yes','-o','ConnectTimeout=10',f'lab-dgx:{REMOTE}/outputs/coffee_review_processing_2026-11-09/origin{o}/{name}',str(prepared/name)],check=True,timeout=30)
    report=json.loads((prepared/'report.json').read_text())
    if report['cuda_initialized'] or set(report['files'])!={n+'.npz' for n in spec['observations']}:raise ValueError('Unexpected CPU preparation output')
    for name,f in report['files'].items():
        if sha256_file(prepared/name)!=f['sha256']:raise ValueError('Prepared image transfer mismatch')
    original=json.loads((raw/'public-pack.json').read_text());key=json.loads((raw/'private-key.json').read_text())
    with np.load(prepared/(meta['anchor']+'.npz'),allow_pickle=False) as z:
        names=['robot0_agentview_left_image','robot0_agentview_right_image','robot0_eye_in_hand_image'];current=[z[n] for n in names]
    from wmd.candidate_bundle import read_candidate
    anchor=json.loads((raw/'data/observations'/meta['anchor']/'manifest.json').read_text());items=[]
    for item in original['items']:
        address=key['items'][item['id']];c=str(address['candidate_seed'])
        if address['source']=='predicted':
            data,_=read_candidate(raw/'data/candidates'/meta['proposals'][c],anchor['digest'])
            future=[data[k] for k in ['future_image','future_image2','future_wrist_image']]
        else:
            with np.load(prepared/(meta['actual'][c]+'.npz'),allow_pickle=False) as z:future=[z[n] for n in names]
        im=Image.new('RGB',(672,508),'white');draw=ImageDraw.Draw(im)
        draw.text((8,5),item['id']+'   CURRENT: left / right / wrist',fill='black')
        draw.text((8,258),'FUTURE: left / right / wrist   (nominal +32 commands)',fill='black')
        for j,v in enumerate(current):im.paste(Image.fromarray(v),(224*j,28))
        for j,v in enumerate(future):im.paste(Image.fromarray(v),(224*j,284))
        path=output/item['image'];im.save(path)
        items.append({**item,'sha256':sha256_file(path),'raw_visual_fingerprint':item['visual_fingerprint'],'visual_fingerprint':fingerprint(path)})
    public={'schema_version':'wmd.coffee-interim-review.v1','rubric':RUBRIC,'items':items,'display_domain':report['display_domain']}
    public['digest']=digest(public);publish(output/'public-pack.json',public)
    publish(output/'processing.json',{'cpu_job':job,'helper_sha256':sha256_file(helper),'report':report,
             'original_raw_pack_sha256':original['digest'],'original_raw_judgments_retained_but_excluded':(raw/'assistant-judgments.json').is_file(),
             'decision':'Correct raw/decoded field-of-view mismatch before new terminal outcome fields are read; no rollout/model changes'})
    print(json.dumps({'directory':str(output),'items':len(items),'pack_sha256':public['digest']}))


def final():
    from PIL import Image,ImageDraw
    raw=ROOT/'outputs/coffee_plan_followup_2026-11-09/grasp-01/review';original=json.loads((raw/'public-pack.json').read_text())
    validate_public(original,raw)
    output=raw.with_name('geometry-review');output.mkdir(exist_ok=False)
    prepared={}
    for o in [210,211,212,213]:
        folder=ROOT/'outputs/coffee_plan_interim_2026-11-09'/f'origin{o}-geometry'
        for item in json.loads((folder/'public-pack.json').read_text())['items']:
            raw_fingerprint=item['raw_visual_fingerprint'];new=folder/item['image']
            if raw_fingerprint in prepared and fingerprint(prepared[raw_fingerprint])!=fingerprint(new):raise ValueError('Ambiguous normalization for identical raw picture pixels')
            prepared[raw_fingerprint]=new
    items=[]
    for item in original['items']:
        source=prepared[fingerprint(raw/item['image'])]
        im=Image.open(source).convert('RGB');draw=ImageDraw.Draw(im);draw.rectangle((0,0,672,27),fill='white')
        draw.text((8,5),item['id']+'   CURRENT: left / right / wrist',fill='black')
        path=output/item['image'];im.save(path);items.append({**item,'sha256':sha256_file(path)})
    public={**original,'items':items};public.pop('digest');public['digest']=digest(public)
    publish(output/'public-pack.json',public)
    key=json.loads((raw/'private-key.json').read_text());key['pack_sha256']=public['digest'];publish(output/'private-key.json',key)
    html=(raw/'review.html').read_text();start=html.index('const pack=')+len('const pack=');_,end=json.JSONDecoder().raw_decode(html[start:])
    (output/'review.html').write_text(html[:start]+json.dumps(public).replace('<','\\u003c')+html[start+end:])
    publish(output/'processing.json',{'display_domain':'official-evaluation-canonical-geometry.v1','raw_public_pack_sha256':original['digest'],
                                     'new_public_pack_sha256':public['digest'],'decoded_predictions_processed_twice':False})
    print(json.dumps({'directory':str(output),'items':len(items),'pack_sha256':public['digest']}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--origin',type=int,choices=[210,211,212,213]);p.add_argument('--final',action='store_true')
    a=p.parse_args()
    if a.final:final()
    elif a.origin:origin(a.origin)
    else:p.error('Use --origin or --final')
