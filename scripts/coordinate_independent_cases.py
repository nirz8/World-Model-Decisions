"""Finite sequential stages, structural failures stop without automatic retries."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];base=ROOT/'outputs/independent_cases_2026-11-11';base.mkdir(exist_ok=True)
start=time.monotonic();stages=[]
try:
    commands=[('setup',[sys.executable,str(ROOT/'scripts/run_independent_evidence_dgx.py'),'--stage','setup']),
              ('collection',[sys.executable,str(ROOT/'scripts/run_independent_cases.py')]),
              ('preprocess',[sys.executable,str(ROOT/'scripts/run_independent_evidence_dgx.py'),'--stage','preprocess'])]
    for n,cmd in commands:
        r=subprocess.run(cmd);stages.append({'stage':n,'exit_code':r.returncode})
        if r.returncode:raise RuntimeError(f'{n} failed')
    pack=json.loads((base/'preprocess/input/pack.json').read_text())
    collection=json.loads((base/'indep-01/result.json').read_text())
    informative=[o for o,s in collection['summary']['origins'].items() if s.get('complete') and len(set(s['candidate_means'].values()))>1]
    if not informative:
        stages.append({'stage':'evidence','status':'unrun_no_measured_candidate_utility_difference'})
    for o in (218,219,220,221):
        if not informative:break
        if len([x for x in pack['cases'] if x['origin']==o])!=2:
            stages.append({'stage':f'e{o}','status':'unavailable_nominal_targets'});continue
        r=subprocess.run([sys.executable,str(ROOT/'scripts/run_independent_evidence_dgx.py'),'--stage',f'e{o}']);stages.append({'stage':f'e{o}','exit_code':r.returncode})
        if r.returncode:raise RuntimeError(f'Evidence stage{o} failed')
    result={'status':'completed','stages':stages}
except BaseException as exc:result={'status':'stopped','stages':stages,'error':repr(exc)};raise
finally:
    result['seconds']=time.monotonic()-start
    with (base/'coordinator-result.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
