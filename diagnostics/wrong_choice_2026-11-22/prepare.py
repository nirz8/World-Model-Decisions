from pathlib import Path
import json, shutil, hashlib, tarfile
import numpy as np

D = Path(__file__).resolve().parent
R = D.parents[1]
B = R/'outputs/wrong_choice_2026-11-22'
I = B/'input'
I.mkdir(parents=True)
old = R/'outputs/coffee_plan_followup_2026-11-09/grasp-01/mirror/grasp-01'
fixed = R/'outputs/fixed_action_forecast_2026-11-11/e210-02'
accuracy = R/'outputs/future_accuracy_2026-11-22/input'
canonical = R/'outputs/coffee_plan_interim_2026-11-09/origin210-geometry/prepared'
def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
lineage = {}
def verify(p,h):
    assert sha(p)==h,p
    lineage[str(p.relative_to(R))]=h

shutil.copytree(accuracy/'observations/e210-obs0096',I/'current')
cases = {c['plan_steps']:c for c in read(accuracy/'pack.json')['cases'] if c['origin']==210}
rows = read(fixed/'completed.json')
scores=[]
for key in ['195','196','197','twenty']:
    case = cases[20 if key=='twenty' else 5]
    folder = accuracy/'candidates'/case['candidate'] if key=='twenty' else old/'candidates'/f'e210-plan{key}'
    shutil.copytree(folder,I/key)
    if key in ('195','twenty'):
        shutil.copyfile(accuracy/'actuals'/(case['id']+'.npz'),I/f'{key}-actual.npz')
        for row in rows['scores']:
            if row['id']!=case['id'] or row['value_steps']!=1: continue
            trace = fixed/row['trace_file']
            meta=read(trace.with_name(trace.stem.replace('call','trace')+'.json'))
            verify(trace,meta['sha256'])
            sample=next(f for f in rows['future_predictions'] if f['id']==case['id'] and f['repeat']==row['repeat'] and f['future_steps']==row['future_steps'])
            pred=fixed/sample['file'];verify(pred,sample['sha256'])
            tag=f"{key}-f{row['future_steps']}-r{row['repeat']}"
            shutil.copyfile(trace,I/(tag+'-score.npz'));shutil.copyfile(pred,I/(tag+'-pred.npz'))
            scores.append(dict(key=key,tag=tag,forecast=row['future_steps'],seed=row['seed'],repeat=row['repeat'],value=row['value']))
    else:
        label=f'e210-full32-c{key}-r0-obs0128'
        path=canonical/(label+'.npz');raw=old/'observations'/label/'observation.npz'
        identity=read(canonical/'report.json')['files'][path.name]
        verify(path,identity['sha256']);verify(raw,identity['source_npz_sha256'])
        with np.load(raw) as z: prop=np.concatenate([z[k] for k in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')])
        with np.load(path) as z: np.savez_compressed(I/f'{key}-actual.npz',proprio=prop,future_image=z['robot0_agentview_left_image'],future_image2=z['robot0_agentview_right_image'],future_wrist_image=z['robot0_eye_in_hand_image'])
assert len(scores)==12
(I/'scores.json').write_text(json.dumps(scores,indent=2))
(B/'lineage.json').write_text(json.dumps(lineage,indent=2))
for n in ['worker.py','launch.py','protocol.md','prepare.py']:shutil.copyfile(D/n,B/n)
files={str(p.relative_to(B)):sha(p) for p in B.rglob('*') if p.is_file()}
(B/'freeze.json').write_text(json.dumps(files,indent=2))
with tarfile.open(B/'input-pack.tgz','w:gz') as t:
    for name in [*files,'freeze.json']: t.add(B/name,arcname=name,recursive=False)
print(sha(B/'input-pack.tgz'))
