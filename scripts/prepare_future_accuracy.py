"""Freeze matched-codec saved-future comparison, without inference or collection."""
import json,shutil,tarfile,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from wmd.assets import sha256_file
from wmd.fixed_forecast import validate_public
base=ROOT/'outputs/future_accuracy_2026-11-22';base.mkdir()
old=ROOT/'outputs/future_sensitivity_2026-11-16'
shutil.copytree(old/'input',base/'input');incoming=base/'input'
pack=validate_public(json.loads((incoming/'pack.json').read_text()))
(incoming/'actuals').mkdir();(incoming/'predictions').mkdir()
ff=ROOT/'outputs/fixed_action_forecast_2026-11-11';keys=json.loads((ff/'private-key.json').read_text())
pre=json.loads((ff/'preprocess/report.json').read_text());lineage=[]
mapping={'future_wrist_image':'robot0_eye_in_hand_image','future_image':'robot0_agentview_left_image','future_image2':'robot0_agentview_right_image'}
def register(p):lineage.append({'path':str(p.relative_to(ROOT)),'sha256':sha256_file(p)})
register(ff/'private-key.json');register(ff/'preprocess/report.json');register(old/'freeze01.json')
for case in pack['cases']:
    cid=case['id'];origin=case['origin'];k=next(k for k in keys if k['id']==cid)
    assert k['origin']==origin and k['plan_steps']==case['plan_steps']
    raw=ff/'actual-preprocess-input/observations'/k['target_raw_sha256']/'observation.npz'
    assert sha256_file(raw)==k['target_raw_sha256'];register(raw)
    with np.load(raw,allow_pickle=False) as z:
        true=np.concatenate([z[x] for x in ('robot0_gripper_qpos','robot0_eef_pos','robot0_eef_quat')])
        np.testing.assert_array_equal(true,k['true_proprio'])
    target=ff/'preprocess'/(k['target_raw_sha256']+'.npz')
    assert sha256_file(target)==pre['files'][target.name]['sha256'];register(target)
    with np.load(target,allow_pickle=False) as z:images={a:z[b] for a,b in mapping.items()}
    assert all(a.shape==(224,224,3) and a.dtype==np.uint8 for a in images.values())
    np.savez_compressed(incoming/'actuals'/(cid+'.npz'),proprio=true,**images)
    stage=ROOT/'outputs/action_encoding_2026-11-15/mirror'/(f'e{origin}-02' if origin in (210,211) else f'e{origin}')
    result=json.loads((stage/'completed.json').read_text());register(stage/'completed.json')
    for r in range(3):
        f=next(f for f in result['forecasts'] if f['id']==cid and f['representation']=='command_only' and f['repeat']==r)
        path=stage/f['file'];assert sha256_file(path)==f['sha256'];register(path)
        with np.load(path,allow_pickle=False) as z:
            assert set(z.files)==set(mapping)|{'normalized_proprio'}
        shutil.copyfile(path,incoming/'predictions'/f'{cid}-r{r}.npz')
source=base/'source01';source.mkdir()
shutil.copytree(ROOT/'src',source/'src',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
files=['configs/assets.lock.json','configs/future-accuracy-2026-11-22.json','scripts/run_job.py','scripts/run_future_accuracy_dgx.py',
    'scripts/prepare_future_accuracy.py','diagnostics/future_accuracy_2026-11-22/worker.py','docs/FUTURE_ACCURACY_2026-11-22.md']
for name in files:
    dest=source/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
def inv(d):return {str(p.relative_to(d)):sha256_file(p) for p in sorted(d.rglob('*')) if p.is_file()}
freeze={'schema':'wmd.future-accuracy-freeze.v1','created_at':datetime.now(timezone.utc).isoformat(),'source_sha256':inv(source),
    'input_sha256':inv(incoming),'lineage':lineage,'prior_result_sha256':{str(p.relative_to(ROOT)):sha256_file(p) for p in sorted((ROOT/'diagnostics').glob('*/evidence/final-report.json'))},'maximum_generation_calls':74}
(base/'freeze01.json').write_text(json.dumps(freeze,indent=2)+'\n')
with tarfile.open(base/'upload01.tar.gz','w:gz') as archive:
    for name in ('source01','input','freeze01.json'):archive.add(base/name,arcname=name)
print(json.dumps({'base':str(base),'input_files':len(freeze['input_sha256']),'source_files':len(freeze['source_sha256']),
    'archive_bytes':(base/'upload01.tar.gz').stat().st_size,'archive_sha256':sha256_file(base/'upload01.tar.gz')}))
