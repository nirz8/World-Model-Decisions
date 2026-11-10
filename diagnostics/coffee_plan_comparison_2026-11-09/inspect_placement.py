"""Read-only post-judgment inspection of the already completed mixed-outcome case."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.coffee_qualification import validate_trace
from wmd.coffee_plan_evidence import lines,read
from wmd.observation_bundle import IMAGES,read_bundle
from wmd.pilot_exchange import publish


def main():
    import numpy as np
    from PIL import Image,ImageDraw
    parent=ROOT/'outputs/coffee_plan_interim_2026-11-09'
    unlocked=read(parent/'outcomes-first-unlock.json')
    assert len(unlocked['fixed_reviews'])==4 and len(unlocked['visible_event_labels'])==24
    for item in unlocked['fixed_reviews']:
        assert sha256_file(parent/f'origin{item["origin"]}-geometry/assistant-judgments.json')==item['judgments_sha256']
    output=parent/'placement-analysis';output.mkdir(exist_ok=False)
    code='''import json,sys,tarfile
from pathlib import Path
r=Path('/raid/users_data/nsassy/World-Model-Decisions');run=r/'outputs/coffee_plan_comparison_2026-11-09/grasp-01';files=[]
for repeat in range(3):
    session=f'e210-full32-c195-r{repeat}';row=json.loads((run/(session+'.json')).read_text());assert row['status']=='finished'
    base=r/'outputs/dgx_limits_2026-11-04'/row['sim_job'];e=json.loads((base/'episode.json').read_text())
    files.append((run/(session+'.json'),session+'/row.json'))
    for name in ['episode.json','steps.jsonl','task-trace.jsonl']:files.append((base/name,session+'/'+name))
    names=[e['initial']['observation'],e['decision']['observation']]+[c['observation'] for c in e['chunks']]
    for name in names:
        for path in (run/'observations'/name).iterdir():
            if path.is_file():files.append((path,'observations/'+name+'/'+path.name))
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as tar:
    for path,name in files:
        assert not path.is_symlink() and path.resolve().is_relative_to(r.resolve())
        tar.add(path,arcname=name,recursive=False)
'''
    archive=output/'completed-trajectories.tar.gz'
    with archive.open('xb') as stream:
        subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lab-dgx','python3 -B -'],
                       input=code.encode(),stdout=stream,stderr=subprocess.PIPE,check=True,timeout=50)
    if archive.stat().st_size>67108864:raise ValueError('Inspection archive exceeds64MiB')
    data=output/'data';data.mkdir()
    with tarfile.open(archive) as tar:
        members=tar.getmembers()
        if len(members)>500 or sum(m.size for m in members)>134217728:raise ValueError('Inspection content cap exceeded')
        for member in members:
            path=data/member.name
            if not member.isfile() or not path.resolve().is_relative_to(data.resolve()) or path.exists():raise ValueError('Unsafe inspection member')
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as stream:stream.write(tar.extractfile(member).read())
    records=[]
    for repeat in range(3):
        session=f'e210-full32-c195-r{repeat}';base=data/session;row=read(base/'row.json');e=read(base/'episode.json')
        check=validate_trace(lines(base/'steps.jsonl'),lines(base/'task-trace.jsonl'),e['completed'],e['success'],e['initial_time'],e['initial_step'])
        legal=[(96,e['decision']['observation'])]+[(c['total_actions'],c['observation']) for c in e['chunks']]
        chosen=sorted({min(range(len(legal)),key=lambda i:abs(legal[i][0]-n)) for n in [96,128,192,208,240,256,272,288,row['actions']]})
        strip=Image.new('RGB',(224*len(chosen),742),'white');draw=ImageDraw.Draw(strip);selected=[]
        draw.text((8,5),f'Actual start210, plan195, continuation{195+repeat}: '+('native success' if row['success'] else 'no native success by600'),fill='black')
        draw.text((8,22),'Post-outcome analyst inspection. Legal raw upright left / right / wrist views. Not a prediction-scoring input.',fill='black')
        for column,index in enumerate(chosen):
            n,name=legal[index];obs,manifest=read_bundle(data/'observations'/name)
            draw.text((224*column+8,49),f'Command{n}',fill='black')
            for camera,key in enumerate(IMAGES):strip.paste(Image.fromarray(np.flipud(obs[key])),(224*column,70+224*camera))
            selected.append({'command':n,'observation':name,'manifest_digest':manifest['digest']})
        path=output/f'origin210-plan195-stream{195+repeat}.png';strip.save(path)
        records.append({'continuation_seed':195+repeat,'success':row['success'],'trace_check':check,'selected_boundaries':selected,
                        'path':str(path.relative_to(ROOT)),'sha256':sha256_file(path)})
    publish(output/'inspection.json',{'archive_sha256':sha256_file(archive),'figures':records,'new_rollouts':0,
        'scope':'post-outcome case selected for divergent continuation outcomes; full independent source-array audit still pending'})
    print(json.dumps({'directory':str(output),'figures':[r['path'] for r in records]}))


if __name__=='__main__':main()
