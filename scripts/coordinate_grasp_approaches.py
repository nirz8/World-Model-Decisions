"""All forecasts before collection; no retries, replacements or favorable-result stop."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];base=ROOT/'outputs/grasp_approaches_2026-11-12';start=time.monotonic();stages=[]
def budget():
    size=sum(f.stat().st_size for folder in base.iterdir() if folder.name.startswith(('prepare-e','post-e')) for f in folder.rglob('*') if f.is_file())
    assert size<=1073741824,'Prepared/evidence storage cap'
try:
    commands=[('preflight',[sys.executable,'scripts/run_grasp_evidence_dgx.py','--stage','preflight'])]
    commands += [(f'prepare-e{o}',[sys.executable,'scripts/run_grasp_evidence_dgx.py','--stage',f'prepare-e{o}']) for o in (218,219,220,221)]
    commands += [('collection',[sys.executable,'scripts/run_grasp_approaches.py']),('preprocess',[sys.executable,'scripts/run_grasp_evidence_dgx.py','--stage','preprocess'])]
    for n,cmd in commands:
        r=subprocess.run(cmd,cwd=ROOT);stages.append({'stage':n,'exit_code':r.returncode})
        if r.returncode:raise RuntimeError(f'{n} failed')
        budget()
    pack=json.loads((base/'preprocess/input/pack.json').read_text());run=json.loads((base/'grasp-01/result.json').read_text())
    for o in (218,219,220,221):
        if len([x for x in pack['cases'] if x['origin']==o])!=4:stages.append({'stage':f'post-e{o}','status':'unavailable_nominal_targets'});continue
        r=subprocess.run([sys.executable,'scripts/run_grasp_evidence_dgx.py','--stage',f'post-e{o}'],cwd=ROOT);stages.append({'stage':f'post-e{o}','exit_code':r.returncode})
        if r.returncode:raise RuntimeError(f'post-e{o} failed')
        budget()
    result={'status':'completed','stages':stages}
except BaseException as exc:result={'status':'stopped','stages':stages,'error':repr(exc)};raise
finally:
    result['seconds']=time.monotonic()-start
    with (base/'coordinator-result.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
