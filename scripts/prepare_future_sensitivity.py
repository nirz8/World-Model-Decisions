"""Freeze exact archived legal value inputs and source; never launch inference."""
import hashlib,json,shutil,tarfile
from datetime import datetime,timezone
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import numpy as np
from wmd.assets import sha256_file
from wmd.fixed_forecast import validate_public
from wmd.future_sensitivity import intervene,CONDITIONS
base=ROOT/'outputs/future_sensitivity_2026-11-16';base.mkdir()
old=ROOT/'outputs/action_encoding_2026-11-15'
shutil.copytree(old/'input',base/'input')
incoming=base/'input';(incoming/'scores').mkdir()
pack=validate_public(json.loads((incoming/'pack.json').read_text()))
inventory=[];lineage=[];cached={}
for origin in (210,211,212,213):
    stage=old/'mirror'/(f'e{origin}-02' if origin in (210,211) else f'e{origin}')
    report=json.loads((stage/'completed.json').read_text());assert report['status']=='completed'
    for row in report['scores']:
        if row['representation']!='command_only':continue
        path=stage/row['trace_file'];trace=json.loads(path.with_name(path.stem.replace('call','trace')+'.json').read_text())
        assert trace['sha256']==sha256_file(path) and trace['future_equal'] and trace['prefix_equal']
        dest=f"e{origin}-p{row['plan']}-r{row['repeat']}.npz";shutil.copyfile(path,incoming/'scores'/dest)
        with np.load(path,allow_pickle=False) as z:
            cached[origin,row['plan'],row['repeat']]=z['input']
            assert np.array_equal(z['input'][:,:,:10],z['output'][:,:,:10])
        inventory.append({k:row[k] for k in ('id','origin','plan','repeat','value','value_seed')}|{'file':dest,'sha256':sha256_file(path)})
        lineage.append({'path':str(path.relative_to(ROOT)),'sha256':sha256_file(path),'input_file':dest})
    lineage.append({'path':str((stage/'completed.json').relative_to(ROOT)),'sha256':sha256_file(stage/'completed.json')})
assert len(inventory)==24
for (o,a,r),recipient in cached.items():
    for condition in CONDITIONS:
        output=intervene(recipient,cached[o,25-a,r],condition)
        assert np.array_equal(output[:,:,:6],recipient[:,:,:6]) and np.array_equal(output[:,:,10:],recipient[:,:,10:])
(incoming/'score-inputs.json').write_text(json.dumps(inventory,indent=2)+'\n')
source=base/'source01';source.mkdir()
shutil.copytree(ROOT/'src',source/'src',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
files=['configs/assets.lock.json','configs/future-sensitivity-2026-11-16.json','scripts/run_job.py','scripts/run_future_sensitivity_dgx.py',
    'scripts/prepare_future_sensitivity.py','diagnostics/future_sensitivity_2026-11-16/worker.py','docs/FUTURE_INPUT_SENSITIVITY_2026-11-16.md',
    'tests/test_future_sensitivity.py']
for name in files:
    dest=source/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
def inventory_files(directory):return {str(p.relative_to(directory)):sha256_file(p) for p in sorted(directory.rglob('*')) if p.is_file()}
prior={str(p.relative_to(ROOT)):sha256_file(p) for p in sorted((ROOT/'diagnostics').glob('*/evidence/final-report.json'))}
freeze={'schema':'wmd.future-sensitivity-freeze.v1','created_at':datetime.now(timezone.utc).isoformat(),'source_sha256':inventory_files(source),
    'input_sha256':inventory_files(incoming),'old_trace_lineage':lineage,'prior_result_sha256':prior,'maximum_generation_calls':98}
(base/'freeze01.json').write_text(json.dumps(freeze,indent=2)+'\n')
with tarfile.open(base/'upload01.tar.gz','w:gz') as archive:
    for name in ('source01','input','freeze01.json'):archive.add(base/name,arcname=name)
print(json.dumps({'base':str(base),'input_files':len(freeze['input_sha256']),'source_files':len(freeze['source_sha256']),
    'old_reports':len(prior),'archive_bytes':(base/'upload01.tar.gz').stat().st_size,'archive_sha256':sha256_file(base/'upload01.tar.gz')}))
